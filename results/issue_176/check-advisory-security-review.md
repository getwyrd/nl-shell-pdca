Attacker-reachable inputs touched: command output (including background and prompt-hook output) and session state that changes the prompt hook or control channel.

No finding. These inputs reach the PTY copy and control-record boundary; checked forged and split markers, output read after `D`/`E`, degraded or closed control channels, hook output, and the tail read's byte and time limits. The patch's tests exercise those attacker-reachable cases, including a forged marker followed by an interactive prompt.

<!-- pdca:leaf-complete -->
