---
id: note_course_it_workshop_shell
title: Shell scripts, quoting and exit status
graph: cs
course_code: CSX14
authorship: project
as_of: "2026-12-02"
covers:
  - {skill: first_shell_script, w: 0.25}
  - {skill: unix_filesystem_basics, w: 0.15}
  - {skill: shell_commands_utilities, w: 0.20}
  - {skill: shell_control_structures, w: 0.20}
  - {skill: shell_debugging_errors, w: 0.20}
sources:
  - title: GNU Bash Reference Manual, quoting and shell parameters
    url: https://www.gnu.org/software/bash/manual/bash.html#Quoting
    licence: GNU Free Documentation License
  - title: GNU Bash Reference Manual, exit status
    url: https://www.gnu.org/software/bash/manual/bash.html#Exit-Status
    licence: GNU Free Documentation License
---

A shell runs commands and connects their inputs and outputs. A script collects these commands in a file so that the same procedure can be repeated. A first line of `#!/bin/sh` asks the operating system to use the system shell when the script runs directly. You can also run `sh script.sh` to choose that interpreter explicitly. Keep the interpreter and the script's syntax consistent. Some convenient Bash features are unavailable in the portable shell.

## Arguments and paths

In a shell script, `$#` is the argument count and `$1` is the first argument. Double quotes allow expansion while keeping the expansion as one argument. Use `"$1"` when the caller supplies one file path. Single quotes preserve characters literally, so `'$1'` passes the text `$1` as an argument. A relative path starts at the process's working directory. It does not automatically start beside the script.

Standard input is where commands conventionally read data. Standard output is where they conventionally write results. Diagnostics go to standard error. A pipeline feeds one command's standard output into the next command's standard input. Redirection changes the input or output of a command. Shell success usually has exit status zero, while nonzero statuses signal an error or a documented alternate result. For instance, a search program can distinguish no matches from an unreadable file. Read the command's documented statuses before treating every nonzero status in the same way.

## Worked example

Save this script as `count-lines.sh`. It accepts a single readable regular file and reports how many newline characters it contains.

```sh
#!/bin/sh
if [ "$#" -ne 1 ]; then
    printf '%s\n' 'Usage: sh count-lines.sh FILE' >&2
    exit 2
fi
file=$1
if [ ! -f "$file" ] || [ ! -r "$file" ]; then
    printf 'Cannot read file: %s\n' "$file" >&2
    exit 1
fi
wc -l < "$file"
```

If a file named `week 1.txt` contains two lines with a newline after each, run `sh count-lines.sh "week 1.txt"` and expect the number 2. The quotes in the calling shell produce one argument. The quotes around `"$file"` preserve one path inside the script. Input redirection also handles a filename that begins with a dash without passing it as an option to `wc`. The script's final status is the status returned by the count command when neither error branch is taken.

## Check yourself

Try a missing path and capture the exit status immediately after the script using `printf '%s\n' "$?"`. It should report 1. With no path it should report 2. An empty readable file should produce a count of zero with a success status.

Further reading [shell quoting](https://www.gnu.org/software/bash/manual/bash.html#Quoting) and [exit status](https://www.gnu.org/software/bash/manual/bash.html#Exit-Status) in the Bash manual.
