## What does this PR do?

A brief summary of the change.

## Why?

What problem does it solve or what feature does it add?

## How to test

1. Kill any running service: `systemctl --user stop voice-daemon`
2. Run from source: `./run-source-linux.sh`
3. (describe the specific test steps)

## Checklist

- [ ] Tested manually with a live microphone
- [ ] Wake word detection still works
- [ ] Push-to-talk still works
- [ ] Stop word ("thanks") still works
- [ ] No regressions in existing voice commands
- [ ] Updated CHANGELOG.md with the change
