"""Untrusted binaries run without inherited secrets, with resource limits, and without network where supported."""
import os
import subprocess
import tempfile

from mcdc import sandbox

PROG = r'''
#include <stdio.h>
#include <stdlib.h>
#include <sys/socket.h>
#include <netinet/in.h>
#include <arpa/inet.h>
int main(int c, char **v){
  if (v[1][0] == 'e') { printf("%s\n", getenv("PL_SECRET") ? "leak" : "clean"); return 0; }
  if (v[1][0] == 'n') { int s = socket(AF_INET, SOCK_STREAM, 0); struct sockaddr_in a = {0};
    a.sin_family = AF_INET; a.sin_port = htons(53); inet_pton(AF_INET, "8.8.8.8", &a.sin_addr);
    printf("%s\n", connect(s, (void *)&a, sizeof a) == 0 ? "online" : "offline"); return 0; }
  for (;;) {}
}
'''


def test_sandbox_contains():
    with tempfile.TemporaryDirectory() as td:
        src, exe = os.path.join(td, "p.c"), os.path.join(td, "p")
        open(src, "w").write(PROG)
        subprocess.run(["clang", "-w", src, "-o", exe], check=True)
        os.environ["PL_SECRET"] = "x"
        try:
            assert sandbox.run([exe, "e"], capture_output=True, text=True).stdout.strip() == "clean"
        finally:
            del os.environ["PL_SECRET"]
        if sandbox.isolated_network():
            assert sandbox.run([exe, "n"], capture_output=True, text=True).stdout.strip() == "offline"
        try:
            sandbox.run([exe, "loop"], capture_output=True, timeout=2)
            assert False, "infinite loop must be stopped"
        except subprocess.TimeoutExpired:
            pass
