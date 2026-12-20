# Big reads

```mermaid
flowchart TD
  Read[Agent reads a file] --> Measure[Hook measures the lines and bytes]
  Measure --> Over[Over the limit: blocked]
  Over --> Pick[Read a part, or hand it to a helper]
```

A hook checks how many lines and bytes a read returns. When a read goes over the limit, the hook blocks it and gives two options.

## Why big reads hurt

Pulling a whole large file into the main agent's context crowds out the work. Earlier instructions and edits lose weight, and later steps get worse.

- A big read is not always wrong.
- Whether you need the whole file depends on the task.
- When you do need the whole file, the main agent still does not need every line in its own context.

## What happens

The hook measures the lines and bytes the read returns. It does not parse shell command text.

- A Read call over the limit is blocked before the file enters context.
- A small file passes, and a big file read with `offset` and a small `limit` passes.
- Missing files, folders, and files with a NUL byte in the first 8192 bytes (treated as binary) pass, so the reader handles them. This includes most UTF-16 files.
- Malformed hook events and negative ranges go to the host tool. A zero limit requests zero lines.
- Shell output over the limit gets a message pointing to the Read tool and naming both options.
- For shell output, the text has already arrived once, so the message steers the next call.

## The two options

Every block message gives the same two options.

- Read only the part you need: call Read with `offset` and `limit`, or run a targeted search such as `grep`.
- When a helper agent is authorized, ask it to read small sections and return a short summary. It follows the same limits.

## Complete reviews

Read the entire diff or report in consecutive slices. Keep the revision fixed, track the last line and continue until the end. A search hit alone cannot establish full coverage. For an indivisible long line, ask the user before raising the limit for that command. Record any unread section as a gap.

## How to change the limit

The defaults are 400 lines and 40000 bytes. You can change either limit with environment variables or flags.

- Set `READ_SIZE_MAX_LINES` and `READ_SIZE_MAX_BYTES` in your shell or in the `env` block of Claude Code settings.
- Pass `--max-lines` and `--max-bytes` when calling the script directly.
- Flags override the environment variables.

## Other agents

The core script uses plain Python 3 and has no agent-specific code. Only the Claude Code wiring ships here, in `plugins/automate-me/hooks/`.

- Check a file or slice: `python3 plugins/automate-me/skills/shared/check_read_size.py file <path>`
- Check command output on stdin: `python3 plugins/automate-me/skills/shared/check_read_size.py output`
- Act on exit 2, which prints the block message on stderr.
