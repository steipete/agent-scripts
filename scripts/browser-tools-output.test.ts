import { expect, spyOn, test } from 'bun:test';
import { printResult, waitForCapture } from './browser-tools';

test('result output separates rows and preserves scalar and pretty formatting', () => {
  const log = spyOn(console, 'log').mockImplementation(() => {});
  try {
    printResult([{ n: 1 }, { n: 2, ok: true }]);
    printResult({ title: 'demo' });
    printResult(null);
    printResult('hello', true);
    printResult([null, { n: 3 }, undefined]);
    expect(log.mock.calls.slice(0, 6)).toEqual([['n: 1'], [''], ['n: 2'], ['ok: true'], ['title: demo'], [null]]);
    expect(log.mock.calls[6]?.[0]).toContain('hello');
    expect(log.mock.calls.slice(7)).toEqual([[null], [''], ['n: 3'], [''], [undefined]]);
  } finally {
    log.mockRestore();
  }
});

test('follow mode removes each temporary listener when capture ends', async () => {
  const signals = ['SIGINT', 'SIGHUP', 'SIGTERM', 'beforeExit'] as const;
  const before = signals.map((event) => process.listeners(event));
  const log = spyOn(console, 'log').mockImplementation(() => {});
  try {
    const capture = waitForCapture('network requests', true);
    const listener = process.listeners('SIGINT').find((fn) => !before[0].includes(fn));
    expect(listener).toBeDefined();
    listener?.('SIGINT');
    await capture;
    expect(signals.map((event) => process.listeners(event))).toEqual(before);
    await waitForCapture('console logs', false, 0);
    expect(log.mock.calls[0]?.[0]).toContain('Monitoring network requests (Ctrl+C to stop)...');
    expect(log.mock.calls[1]?.[0]).toContain('Capturing console logs for 0 seconds...');
  } finally {
    log.mockRestore();
  }
});
