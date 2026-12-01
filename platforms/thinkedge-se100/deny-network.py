"""Fail closed on new network connections for a synthetic local test."""
import ctypes
import errno
import os
import socket
import sys

lib=ctypes.CDLL('libseccomp.so.2', use_errno=True)
lib.seccomp_init.argtypes=[ctypes.c_uint32]
lib.seccomp_init.restype=ctypes.c_void_p
lib.seccomp_syscall_resolve_name.argtypes=[ctypes.c_char_p]
lib.seccomp_syscall_resolve_name.restype=ctypes.c_int
lib.seccomp_rule_add.argtypes=[ctypes.c_void_p,ctypes.c_uint32,ctypes.c_int,ctypes.c_uint]
lib.seccomp_load.argtypes=[ctypes.c_void_p]
lib.seccomp_release.argtypes=[ctypes.c_void_p]
context=lib.seccomp_init(0x7fff0000)
assert context
try:
    for name in (b'socket',b'connect',b'sendto',b'sendmsg',b'sendmmsg',b'io_uring_setup'):
        syscall=lib.seccomp_syscall_resolve_name(name)
        assert syscall>=0 and lib.seccomp_rule_add(context,0x00050000|errno.EPERM,syscall,0)==0, name
    assert lib.seccomp_load(context)==0
finally:
    lib.seccomp_release(context)
try:
    socket.socket(socket.AF_INET,socket.SOCK_STREAM)
except PermissionError as denied:
    assert denied.errno==errno.EPERM
else:
    raise SystemExit('Offline isolation self-check failed')
print('OFFLINE_NETWORK_SELF_CHECK=PASS',flush=True)
os.execv(sys.argv[1],sys.argv[1:])
