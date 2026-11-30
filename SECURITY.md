# Security policy

Alnitak is a local desktop assistant that can open programs, move files and listen to a microphone, so
security reports are welcome and taken seriously.

## Reporting a vulnerability

Please **do not open a public issue** for a security problem. Use GitHub's private
"Report a vulnerability" button in the **Security** tab of the repository. Include the version
(`alnitak --version`), your operating system and the steps to reproduce. Expect a first answer within a
week. Fixes are released first and described publicly afterwards.

## Threat model

| Asset | Threat | Control |
|---|---|---|
| Your programs and files | A mis-heard or hostile sentence runs something | Applications come only from your own list, built-in aliases or the OS's installed-application index. Sentences are never passed to a shell |
| Your files | Organizing moves things where it should not | Moves only, never deletes. Preview and confirmation first. Refuses drive roots and the home folder. Never moves through a symlink or junction. `undo` validates every entry of its log |
| Your terminal | Text from files, clipboard or notes carries escape sequences | All output goes through `text.clean` (ANSI/OSC sequences, control and bidirectional-override characters removed) |
| Your system | Opening a file found by search launches malware | Search results open only from an allow-list of document, image, audio, video and archive types |
| Your browser | Opening an unwanted or crafted address | Only `http`/`https`, no whitespace, no credentials in the address, length limited |
| Your clipboard | Clipboard hijacking | Alnitak never pastes into other programs. Clipboard text is displayed, not spoken |
| Your privacy | Audio or text leaves the machine | Everything is local. By default audio is recorded only while the talk key is held. With the opt-in `--wake` mode the microphone is watched continuously, but audio only ever lives in memory: speech that is not addressed to Alnitak is transcribed locally and discarded at once (not shown, logged or stored), and nothing is written to disk. The HUD shows `● MIC` whenever the microphone is being watched. No telemetry. The optional LLM only talks to a loopback address |
| Your commands | A video, a neighbour or Alnitak's own voice triggers commands (wake word mode) | Opt-in only. The wake word must start the sentence (fuzzy match, look-alikes tested). Alnitak is deaf while it speaks. At most 10 spoken commands per minute. **Confirmations are never accepted through the wake path**: closing a window or organizing files needs someone to hold the physical talk key and answer. "Stop listening" pauses the microphone and only the physical key resumes it. `--wake` refuses to start without the global talk key |
| Your actions | The optional local LLM is tricked (prompt injection) into doing harm | The model sees only what you typed or said, never clipboard, notes, file names or web content. It cannot run anything: it picks one tool from a fixed list, arguments are validated, and the result goes through the normal dispatcher with its confirmations. Tools that could be abused (writing the clipboard, opening arbitrary addresses, closing windows, undo, exit) are not offered. The chosen action is shown before it runs |
| Your text | The model server is remote, proxied or redirects | Only `localhost`/`127.0.0.1`/`[::1]` is accepted, proxies and redirects are ignored, answers are size-limited and requests time out |
| Availability | Hostile input crashes or hangs the assistant | Input length limit, bounded timers, no crash on any parse error, regular expressions tested against very large inputs |
| Your data | Other local users read notes or configuration | On Linux and macOS the data directory is mode 700 and its files 600. On Windows the profile's access control applies |

## Known limits (accepted risks)

- **Anything that can write to `~/.alnitak/config.json` can add an application command** that runs when you say its name. That file is as trusted as your own shell profile; protect your account accordingly.
- **A voice command can be spoken by anything your microphone hears** (a video, another person). Risky actions (organizing files, closing a window) ask for confirmation, but a spoken "yes" is also just a sound. In wake word mode this also applies to the *commands* themselves, which is why they are limited to low-impact actions plus confirmations that need the physical key. If that is still too much, use push-to-talk only (the default).
- The speech model is downloaded from Hugging Face on first use and trusted as published. You can point `--model` at a local folder instead.
- A small local model can misunderstand you, and it can be steered by what you say to it (for example audio from a video). That is why it can only pick low-impact tools and why risky ones still ask for confirmation. Its free-text answers are labelled as the model's words with no action taken, because a model can claim to have done something it did not do. With `qwen2.5:3b` it picked the right action for 19 of 21 free-form test sentences; the misses were harmless but real, so check the `→ ...` line before relying on it.
- The global push-to-talk hotkey is implemented with `pynput`, which receives key events system-wide. Alnitak only compares them with the talk key and stores nothing. Use `--enter-to-talk` to avoid a global hook.
- A file can be replaced between Alnitak's last check and the move (a classic race). Exploiting it needs write access to the same folder.

## Checks that run on every change

`pytest` (including `tests/test_security.py`, one regression test per audit finding), `ruff`, and
`scripts/pentest.py`, a set of offensive probes you can run yourself.
