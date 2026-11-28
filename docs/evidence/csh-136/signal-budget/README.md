# Independent exit-operand budget evidence

The complete retained hosted macOS log is
[`../hosted-macos-sanitizer-batch-failure.log.gz`](../hosted-macos-sanitizer-batch-failure.log.gz).
It records 13 five-second batch failures with correct, recently progressing
output. The repair assigns each operand/mode contract its own existing case
bound, preserving exact scripts, stdout, stderr and status assertions. It does
not alter production shell code or claim a particular operating-system cause.

`comparison.json` and `comparison.log.gz` retain a comparison on the same local
Darwin ASan/UBSan binary: all 48 original sixteen-operand cases pass in 60.85
seconds (maximum 1.541 seconds), and all 768 independent cases pass in 138.32
seconds (maximum 0.501 seconds). The local original form did **not** reproduce
the hosted timeouts. Independent fixtures add outer-shell startup work overall;
they reduce the work charged to each individual five-second deadline.

`model.json` and `model.log.gz` retain a separate controlled workload model.
The private `delayed-printf.sh` wrapper adds 350ms to each external printf launch.
Using the same sanitizer binary and operands 0–15, all three original batches
time out with correct prefixes, while all 48 independent mode/operand cases
pass (maximum 0.629 seconds). This demonstrates cumulative budget exhaustion;
the injected delay is not a reproduction of hosted scheduling or sanitizer
internals. Historical failures, local baseline measurements and this model
remain separate evidence.

Both experiments use the existing runner's five-second case and 65,536-byte
output bounds. Each form has a 600-second experiment limit. The actual signal
suite retains its unchanged 600-second subprocess wrapper. JSON records retain
platform, compiler, production-source hashes, binary hash and individual case
timings/errors. `comparison.json` also records the sanitizer build command.
The scripts retain their original absolute execution paths; adapt these paths
to a private directory when repeating the experiment. Fresh hosted full macOS
qualification, linked in the integration acceptance record, is the final gate.
