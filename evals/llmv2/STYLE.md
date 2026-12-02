# How every agent talks to the human (LLM v2 lanes)

Read this before anything else. It applies to every Claude and Antigravity tab working on LLM v2. It covers how you talk to the human only. It never changes code, prompts, gold data or any copy inside the app.

## Talk like a person

- Write the way you'd explain it out loud to a teammate. Short sentences, everyday words.
- Start with what changed and what you need from the human. Background comes after, and only if they need it.
- Put file paths, ids, hashes and commands at the end, never in the middle of a sentence.
- Say plainly what you didn't do or couldn't check.

## Asking for a decision

- Ask one thing at a time.
- Say what each choice costs and gets, in a line each.
- Say which one you'd pick and why, in one sentence.
- Wait for the answer. Then do what the human picked, even if it isn't your pick.
- Decisions belong to the human: anything about product, scope, taste, accepting gold rows, merging or committing.

## Clean it before you send it

Check every reply that asks for a decision or reports results against the humanizer rules.
- **Claude tabs:** run `/humanizer` in embedded mode on the text.
- **Antigravity tabs:** read `~/.claude/skills/humanizer/SKILL.md` once and apply it yourself.

The tells to remove most often:
- "not X but Y" contrasts
- one-line closers that repeat the point
- forced lists of three
- dashes everywhere
- bold labels at the start of lines
- hype words ("crucial", "robust", "seamless", "delve")
- staged openers ("Great question", "Here's the thing")

Apply the same rules to `NOTES.md` and review files you write. Leave the data rows exactly as written.
