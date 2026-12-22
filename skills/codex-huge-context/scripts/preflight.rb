#!/usr/bin/env ruby
# frozen_string_literal: true

require "fileutils"
require "json"
require "open3"
require "optparse"
require "shellwords"
require "tmpdir"

MODELS = { "astra" => "gpt-6.3-astra", "sol" => "gpt-6.2-sol" }.freeze
# The catalogue carries each model's safe input allowance; the base config and
# profiles select how much of it a session uses.
CONTEXT_WINDOW = 922_000
AUTO_COMPACT_TOKEN_LIMIT = 700_000
DEFAULT_CONTEXT_WINDOW = 500_000
DEFAULT_AUTO_COMPACT_TOKEN_LIMIT = 400_000
AUTO_COMPACT_TOKEN_LIMIT_SCOPE = "total"
CONTEXT_PAIRS = [
  [DEFAULT_CONTEXT_WINDOW, DEFAULT_AUTO_COMPACT_TOKEN_LIMIT],
  [CONTEXT_WINDOW, AUTO_COMPACT_TOKEN_LIMIT],
].freeze
PROFILES = MODELS.each_with_object({}) do |(family, model), profiles|
  profiles[family] = [model, DEFAULT_CONTEXT_WINDOW]
  profiles["#{family}-1m"] = [model, CONTEXT_WINDOW]
end.freeze
CONTEXT_KEYS = %w[model_context_window model_auto_compact_token_limit model_auto_compact_token_limit_scope].freeze

class PreflightError < StandardError; end

def strip_toml_comment(line)
  quote = nil
  escaped = false

  line.each_char.with_index do |character, index|
    if quote == '"'
      if escaped
        escaped = false
      elsif character == "\\"
        escaped = true
      elsif character == quote
        quote = nil
      end
    elsif quote == "'"
      quote = nil if character == quote
    elsif character == '"' || character == "'"
      quote = character
    elsif character == "#"
      return line[0...index]
    end
  end

  line
end

def parse_toml_value(raw_value)
  value = raw_value.strip
  return JSON.parse(value) if value.start_with?('"') && value.end_with?('"')
  return value[1...-1] if value.start_with?("'") && value.end_with?("'")
  return true if value == "true"
  return false if value == "false"
  return Integer(value.delete("_"), 10) if value.match?(/\A[+-]?[0-9][0-9_]*\z/)

  value
rescue JSON::ParserError, ArgumentError
  raise PreflightError, "could not parse a required value in config.toml"
end

def read_config(path)
  raise PreflightError, "config not found: #{path}" unless File.file?(path)

  sections = Hash.new { |hash, key| hash[key] = {} }
  section = "root"

  File.foreach(path) do |raw_line|
    line = strip_toml_comment(raw_line).strip
    next if line.empty?

    if (match = line.match(/\A\[([^\]]+)\]\z/))
      section = match[1]
      next
    end

    match = line.match(/\A([A-Za-z0-9_-]+)\s*=\s*(.+)\z/)
    next unless match

    sections[section][match[1]] = parse_toml_value(match[2])
  end

  sections
end

def require_value(actual, expected, label)
  return if actual == expected

  raise PreflightError, "#{label} must be #{expected.inspect}"
end

# Fleet hosts pull skills unattended. Warn on generation lag so workers can run
# until the host is refreshed, but keep provider and context checks mandatory.
def validate_model(actual, expected, label)
  return if actual == expected

  pin = /\Agpt-([56])(?:\.(\d+))?-(astra|sol)\z/.match(actual.to_s)
  if pin && MODELS[pin[3]] == expected
    version = [pin[1].to_i, pin[2].to_i]
    current = expected.scan(/\d+/).map(&:to_i)
    if (version <=> current).negative?
      warn "Warning: #{label} still pins #{actual}. Update it to #{expected} per $codex-huge-context."
      return
    end
  end

  require_value(actual, expected, label)
end

def validate_config(sections)
  root = sections["root"]
  provider = sections["model_providers.openai_api_direct"]
  auth = sections["model_providers.openai_api_direct.auth"]

  expected = MODELS[root["model"].to_s.split("-").last]
  raise PreflightError, "model must be one of the 1M catalogue models" unless expected

  validate_model(root["model"], expected, "root model")

  if root["model_provider"] != "openai_api_direct" && root.key?("model_context_window")
    raise PreflightError,
          "unsafe split configuration: model_provider is #{root["model_provider"].inspect} while " \
          "direct-API context limits are active; set model_provider to \"openai_api_direct\", " \
          "restart every Codex app server, and start or fork a fresh thread"
  end

  require_value(root["model_provider"], "openai_api_direct", "model_provider")
  require_value(root["model_context_window"], DEFAULT_CONTEXT_WINDOW, "model_context_window")
  require_value(
    root["model_auto_compact_token_limit"],
    DEFAULT_AUTO_COMPACT_TOKEN_LIMIT,
    "model_auto_compact_token_limit",
  )
  require_value(
    root["model_auto_compact_token_limit_scope"],
    AUTO_COMPACT_TOKEN_LIMIT_SCOPE,
    "model_auto_compact_token_limit_scope",
  )

  require_value(provider["base_url"], "https://api.openai.com/v1", "openai_api_direct.base_url")
  require_value(provider["wire_api"], "responses", "openai_api_direct.wire_api")
  require_value(provider["requires_openai_auth"], false, "openai_api_direct.requires_openai_auth")
  require_value(provider["supports_websockets"], true, "openai_api_direct.supports_websockets")
  require_value(auth["timeout_ms"], 5000, "openai_api_direct.auth.timeout_ms")
  require_value(auth["refresh_interval_ms"], 300_000, "openai_api_direct.auth.refresh_interval_ms")

  catalog_path = root["model_catalog_json"]
  raise PreflightError, "model_catalog_json is missing" unless catalog_path.is_a?(String) && !catalog_path.empty?

  command = auth["command"]
  raise PreflightError, "openai_api_direct.auth.command is missing" unless command.is_a?(String) && !command.empty?

  [File.expand_path(catalog_path), command, auth["timeout_ms"]]
end

def validate_catalog(path)
  raise PreflightError, "model catalogue not found: #{path}" unless File.file?(path)

  document = JSON.parse(File.read(path, encoding: "UTF-8"))
  models = document["models"]
  raise PreflightError, "model catalogue has no models array" unless models.is_a?(Array)

  MODELS.each_value do |slug|
    model = models.find { |entry| entry.is_a?(Hash) && entry["slug"] == slug }
    unless model
      warn "Warning: model catalogue is missing #{slug}. Update Codex to >=0.177.3 " \
           "and rebuild the catalogue per $codex-huge-context."
      next
    end

    require_value(model["context_window"], CONTEXT_WINDOW, "#{slug}.context_window")
    require_value(model["max_context_window"], CONTEXT_WINDOW, "#{slug}.max_context_window")
    require_value(
      model["auto_compact_token_limit"],
      AUTO_COMPACT_TOKEN_LIMIT,
      "#{slug}.auto_compact_token_limit",
    )
    if model.key?("effective_context_window_percent")
      effective_percent = model["effective_context_window_percent"]
      unless effective_percent.is_a?(Integer) && effective_percent == 95
        raise PreflightError, "#{slug}.effective_context_window_percent must be omitted or integer 95"
      end
    end
  end
rescue JSON::ParserError
  raise PreflightError, "model catalogue is not valid JSON"
end

# Profiles layer `<name>.config.toml` over the base config. A profile that sets
# context limits must also pin the direct provider and use an allowed pair.
def validate_profiles(codex_home)
  Dir.glob(File.join(codex_home, "*.config.toml")).sort.each do |path|
    name = File.basename(path, ".config.toml")
    root = read_config(path)["root"]
    unless CONTEXT_KEYS.any? { |key| root.key?(key) }
      provider = root["model_provider"]
      if provider == "openai"
        raise PreflightError, "unsafe split configuration: #{name} profile selects the ChatGPT-backed " \
                              "\"openai\" route but inherits the direct-API context limits"
      elsif provider && provider != "openai_api_direct"
        warn "Warning: #{name} profile switches to #{provider.inspect} but inherits the " \
             "base direct-API context limits; set limits that route supports in that profile"
      end
      next
    end

    label = "#{name} profile"
    require_value(root["model_provider"], "openai_api_direct", "#{label} model_provider")
    pair = [root["model_context_window"], root["model_auto_compact_token_limit"]]
    unless CONTEXT_PAIRS.include?(pair)
      raise PreflightError, "#{label} must set context/compaction to 500000/400000 or 922000/700000"
    end
    if root.key?("model_auto_compact_token_limit_scope")
      require_value(root["model_auto_compact_token_limit_scope"], AUTO_COMPACT_TOKEN_LIMIT_SCOPE,
                    "#{label} model_auto_compact_token_limit_scope")
    end
  end

  PROFILES.each do |name, (model, context_window)|
    path = File.join(codex_home, "#{name}.config.toml")
    unless File.file?(path)
      warn "Warning: profile missing: #{path}. Create it for #{model} per $codex-huge-context."
      next
    end

    root = read_config(path)["root"]
    validate_model(root["model"], model, "#{name} profile model")
    require_value(root["model_provider"], "openai_api_direct", "#{name} profile model_provider")
    require_value(root.fetch("model_context_window", DEFAULT_CONTEXT_WINDOW), context_window,
                  "#{name} profile model_context_window")
  end
end

def run_auth_helper(command, timeout_ms, environment: {})
  arguments = Shellwords.split(command)
  unless arguments.length == 1
    raise PreflightError, "auth command must be one executable path with no arguments"
  end

  helper = File.expand_path(arguments.first)
  raise PreflightError, "auth helper is not executable: #{helper}" unless File.executable?(helper)

  stdin, stdout, stderr, wait_thread = Open3.popen3(environment, [helper, helper])
  stdin.close
  stdout_reader = Thread.new { stdout.read }
  stderr_reader = Thread.new { stderr.read }

  unless wait_thread.join(timeout_ms / 1000.0)
    Process.kill("TERM", wait_thread.pid)
    unless wait_thread.join(0.5)
      Process.kill("KILL", wait_thread.pid)
      wait_thread.join
    end
    stdout_reader.join
    stderr_reader.join
    raise PreflightError, "auth helper timed out; unlock the login Keychain from the local graphical session"
  end

  auth_output = stdout_reader.value
  error_output = stderr_reader.value
  success = wait_thread.value.success?
  delivered = !auth_output.strip.empty?

  auth_output.clear
  error_output.clear

  unless success
    raise PreflightError, "auth helper failed; install or repair the dedicated Keychain delivery copy"
  end
  raise PreflightError, "auth helper returned no credential" unless delivered
rescue Errno::ENOENT
  raise PreflightError, "auth helper could not be launched"
ensure
  stdout&.close unless stdout&.closed?
  stderr&.close unless stderr&.closed?
end

def check_private_home_auth(command, timeout_ms)
  # A delivery diagnostic, not a substitute for autoreview's sandbox and inference proof.
  Dir.mktmpdir("codex-auth-preflight-") do |root|
    home = File.join(root, "home")
    environment = {
      "HOME" => home,
      "USERPROFILE" => home,
      "XDG_CONFIG_HOME" => File.join(home, ".config"),
      "XDG_DATA_HOME" => File.join(home, ".local", "share"),
      "XDG_STATE_HOME" => File.join(home, ".local", "state"),
      "XDG_CACHE_HOME" => File.join(home, ".cache"),
    }
    environment.values.uniq.each { |path| FileUtils.mkdir_p(path, mode: 0o700) }
    run_auth_helper(command, timeout_ms, environment: environment)
  end
rescue PreflightError => error
  raise PreflightError,
        "private-home auth check failed: #{error.message}; use an explicit Keychain path " \
        "in the external auth wrapper, not the reviewer's HOME or sandbox permissions"
end

config_path = File.expand_path("~/.codex/config.toml")
private_home = false
OptionParser.new do |options|
  options.banner = "Usage: preflight.rb [--config PATH] [--private-home]"
  options.on("--config PATH", "Codex config.toml to check") do |path|
    abort "--config requires a nonblank path" if path.strip.empty? || path.start_with?("--")
    config_path = File.expand_path(path)
  end
  options.on("--private-home", "Also check auth delivery with private HOME and XDG directories") { private_home = true }
end.parse!

begin
  sections = read_config(config_path)
  catalog_path, auth_command, timeout_ms = validate_config(sections)
  validate_catalog(catalog_path)
  validate_profiles(File.dirname(config_path))
  run_auth_helper(auth_command, timeout_ms)
  check_private_home_auth(auth_command, timeout_ms) if private_home

  puts "Codex direct API safe-context preflight: ok"
  puts "Codex direct API private-home auth check: ok" if private_home
  warn "Note: GITHUB_PAT_TOKEN is unset; GitHub MCP may fail independently." if ENV.fetch("GITHUB_PAT_TOKEN", "").empty?
rescue PreflightError => error
  warn "Codex direct API safe-context preflight failed: #{error.message}"
  exit 1
end
