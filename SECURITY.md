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
| Your settings | A sentence, the wake word or the local model changes how Alnitak starts | Settings change only when a person clicks Save in the Settings window; no voice or model tool reaches them. Every value is checked against a fixed list or pattern before it is saved and again when `config.json` is read, field by field, so a hostile or corrupt file only falls back to defaults |
| Your computer | A tampered installer or a build from someone's machine | Every download (Windows installer, Linux AppImage, macOS disk image) is built only by GitHub Actions from a release tag, after `pip-audit` and a self-check of the frozen app. It ships with its SHA-256 and a signed build provenance attestation (`gh attestation verify ... --repo cr4ck3r-ssh/alnitak`). The workflow's actions are pinned to commit hashes. The build jobs, which run third-party code, are read-only; only a separate publish job, which runs no third-party Python, can write the release and sign attestations, after re-checking every hash |
| Your microphone | A stuck key or button keeps recording | A recording stops after 30 seconds, and a new one needs the key or button to come up first (held keys repeat "key down") |
| Your computer | The installer asks for more rights than it needs | It installs for the current user only (`PrivilegesRequired=lowest`): no administrator rights, no UAC prompt, nothing outside your profile |
| Your files | A crafted shortcut abuses a command-line option of `Alnitak.exe` | The only option is `--selftest <file>` (used by CI), which creates a new file and never overwrites an existing one |

## Known limits (accepted risks)

- **Anything that can write to `~/.alnitak/config.json` can add an application command** that runs when you say its name. That file is as trusted as your own shell profile; protect your account accordingly.
- **A voice command can be spoken by anything your microphone hears** (a video, another person). Risky actions (organizing files, closing a window) ask for confirmation, but a spoken "yes" is also just a sound. In wake word mode this also applies to the *commands* themselves, which is why they are limited to low-impact actions plus confirmations that need the physical key. If that is still too much, use push-to-talk only (the default).
- The speech model is downloaded from Hugging Face on first use (with their telemetry turned off). Each model the Settings window offers is pinned to an exact commit, so a changed or replaced model upstream is never picked up silently; other names given with `--model` use the latest version. You can point `--model` at a local folder instead.
- **The Windows installer is not code-signed yet**, so SmartScreen warns about it. Check the SHA-256 or the build attestation instead of trusting the file name.
- **The macOS app is ad-hoc signed but not notarized by Apple**, and the Linux AppImage is not signed. Both are experimental. They carry the same SHA-256 files and build attestations. The AppImage bundles the PortAudio library of the Ubuntu image it was built on, so a PortAudio fix reaches you with the next Alnitak release. The tool that packs the AppImage (appimagetool 1.9.1) is refused unless its SHA-256 matches the pinned value.
- **On macOS, F9 needs the Input Monitoring permission**, which lets an app see every key you press. Alnitak only compares keys with the talk key, but if you prefer not to grant it, the ● button works without it.
- **The program folder (`%LOCALAPPDATA%\Programs\Alnitak`) is writable by your own user**, as for any per-user install. Malware already running as you could replace files there; that is outside what Alnitak can defend against.
- `~/.alnitak/app.log` (desktop app only) records startup and speech-model errors, never what you said or typed. It is private to your user and cleared at every start.
- A small local model can misunderstand you, and it can be steered by what you say to it (for example audio from a video). That is why it can only pick low-impact tools and why risky ones still ask for confirmation. Its free-text answers are labelled as the model's words with no action taken, because a model can claim to have done something it did not do. With `qwen2.5:3b` it picked the right action for 19 of 21 free-form test sentences; the misses were harmless but real, so check the `→ ...` line before relying on it.
- The global push-to-talk hotkey is implemented with `pynput`, which receives key events system-wide. Alnitak only compares them with the talk key and stores nothing. Use `--enter-to-talk` to avoid a global hook.
- A file can be replaced between Alnitak's last check and the move (a classic race). Exploiting it needs write access to the same folder.

## Checks that run on every change

`pytest` (including `tests/test_security.py`, one regression test per audit finding), `ruff`, and
two sets of offensive probes you can run yourself: `scripts/pentest.py` (the assistant) and
`scripts/pentest_app.py` (the desktop app: `config.json` and Settings fuzzing, the launcher's
options, the lock and the restart). Every release build also runs `pip-audit` and a self-check of
the frozen app before anything is published.
