#!/usr/bin/env python3
"""Inspect or remove mutating macOS ACL grants without parsing ls output."""

import argparse
import ctypes
import errno
import os
import stat
import sys


ACL_TYPE_EXTENDED = 0x100
ACL_FIRST_ENTRY = 0
ACL_NEXT_ENTRY = -1
ACL_EXTENDED_ALLOW = 1
# Darwin sys/acl.h: write/add_file, delete, append/add_subdirectory,
# delete_child, writeattr, writeextattr, writesecurity, chown; sys/kauth.h
# also permits generic-all and generic-write rights expanded by authorization.
WRITE_PERMISSIONS = (1 << 2, 1 << 4, 1 << 5, 1 << 6, 1 << 8, 1 << 10, 1 << 12, 1 << 13, 1 << 21, 1 << 23)


def mutating_grant(tag, permissions):
    return tag == ACL_EXTENDED_ALLOW and any(permissions & bit for bit in WRITE_PERMISSIONS)


def load_library():
    if sys.platform != "darwin":
        raise OSError("native ACL inspection requires macOS")
    library = ctypes.CDLL("/usr/lib/libSystem.B.dylib", use_errno=True)
    pointer = ctypes.c_void_p
    declarations = {
        "acl_get_fd_np": ([ctypes.c_int, ctypes.c_int], pointer),
        "acl_get_entry": ([pointer, ctypes.c_int, ctypes.POINTER(pointer)], ctypes.c_int),
        "acl_get_tag_type": ([pointer, ctypes.POINTER(ctypes.c_int)], ctypes.c_int),
        "acl_get_permset_mask_np": ([pointer, ctypes.POINTER(ctypes.c_uint64)], ctypes.c_int),
        "acl_delete_entry": ([pointer, pointer], ctypes.c_int),
        "acl_valid": ([pointer], ctypes.c_int),
        "acl_set_fd_np": ([ctypes.c_int, pointer, ctypes.c_int], ctypes.c_int),
        "acl_free": ([pointer], ctypes.c_int),
    }
    for name, (arguments, result) in declarations.items():
        function = getattr(library, name)
        function.argtypes = arguments
        function.restype = result
    return library


def checked(result):
    if result < 0:
        error = ctypes.get_errno()
        raise OSError(error, os.strerror(error))
    return result


def entries(library, acl):
    result = []
    selector = ACL_FIRST_ENTRY
    while True:
        entry = ctypes.c_void_p()
        ctypes.set_errno(0)
        if library.acl_get_entry(acl, selector, ctypes.byref(entry)) != 0:
            if ctypes.get_errno() == errno.EINVAL:
                return result
            checked(-1)
        selector = ACL_NEXT_ENTRY
        tag = ctypes.c_int()
        permissions = ctypes.c_uint64()
        checked(library.acl_get_tag_type(entry, ctypes.byref(tag)))
        checked(library.acl_get_permset_mask_np(entry, ctypes.byref(permissions)))
        result.append((entry, mutating_grant(tag.value, permissions.value)))


def inspect_fd(library, descriptor, action):
    ctypes.set_errno(0)
    acl = library.acl_get_fd_np(descriptor, ACL_TYPE_EXTENDED)
    if not acl:
        error = ctypes.get_errno()
        # Darwin returns ENOENT for an absent extended ACL on an open fd.
        if error == errno.ENOENT:
            return True
        raise OSError(error, "unable to read native ACL")
    try:
        checked(library.acl_valid(acl))
        current = entries(library, acl)
        if action == "check-empty":
            return not current
        if action == "check-writes":
            return not any(mutates for _, mutates in current)
        # Reverse deletion keeps the earlier native entry pointers valid.
        for entry, mutates in reversed(current):
            if mutates:
                checked(library.acl_delete_entry(acl, entry))
        if any(mutates for _, mutates in current):
            checked(library.acl_valid(acl))
            checked(library.acl_set_fd_np(descriptor, acl, ACL_TYPE_EXTENDED))
        return True
    finally:
        library.acl_free(acl)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check-empty", "check-writes", "strip-writes"))
    parser.add_argument("path")
    args = parser.parse_args()
    try:
        library = load_library()
        mode = os.lstat(args.path).st_mode
        # ACL inspection needs search access, not permission to list a directory.
        access = (0x40000000 | os.O_DIRECTORY) if stat.S_ISDIR(mode) else os.O_RDONLY
        descriptor = os.open(args.path, access | os.O_NOFOLLOW | os.O_NONBLOCK)
        try:
            metadata = os.fstat(descriptor)
            if not (stat.S_ISREG(metadata.st_mode) or stat.S_ISDIR(metadata.st_mode)):
                raise OSError("ACL target must be a regular file or directory")
            if args.action == "strip-writes" and (
                not stat.S_ISDIR(metadata.st_mode) or metadata.st_uid != os.getuid()
            ):
                raise OSError("ACL repair requires a current-user-owned directory")
            safe = inspect_fd(library, descriptor, args.action)
            if args.action == "strip-writes":
                safe = inspect_fd(library, descriptor, "check-writes")
            return 0 if safe else 1
        finally:
            os.close(descriptor)
    except OSError as error:
        print("op-profile: ACL inspection or repair failed: " + str(error), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
