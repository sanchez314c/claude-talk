# Claude Talk -- Development Workflow

## Branching Strategy

- `main` -- stable, production-ready code
- Feature branches: `feature/description`
- Bug fix branches: `fix/description`

## Development Cycle

1. Stop the production service: `systemctl --user stop voice-daemon`
2. Make changes to `voice-daemon.py`
3. Test with `./run-source-linux.sh`
4. Verify wake word, PTT, stop word, and filler detection all work
5. Update `CHANGELOG.md` with a new version entry
6. Commit with conventional format: `feat:`, `fix:`, `refactor:`, etc.
7. Push and open a PR using the PR template

## Testing Workflow

There is no automated test suite. All testing is manual with a live microphone:

```bash
# 1. Kill production service
systemctl --user stop voice-daemon

# 2. Launch dev instance
./run-source-linux.sh

# 3. Run through test matrix
# - Say "Master Control" -> verify beep
# - Dictate a sentence -> say "thanks" -> verify submission
# - Hold Right Alt -> speak -> release -> verify transcription
# - Say "Claude stop" -> verify Escape is sent
# - Dictate with filler words -> verify silence timer resets
# - Test with background noise (TV/music)

# 4. Check logs
tail -f /tmp/voice-daemon.log
```

## Release Process

1. Ensure all changes are tested manually
2. Update version in `CHANGELOG.md`
3. Commit: `git commit -m "feat: description of change"`
4. Push: `git push origin main`
5. Users update by pulling and re-running `./install.sh`

## CI/CD

No CI/CD pipeline. The project is a single Python file with no build step. Testing requires physical hardware (GPU, microphone).

## Versioning

Follows semantic versioning:
- **Major** (X.0.0): Breaking changes to voice commands or behavior
- **Minor** (0.X.0): New features (new voice commands, new modes)
- **Patch** (0.0.X): Bug fixes, documentation, minor improvements
