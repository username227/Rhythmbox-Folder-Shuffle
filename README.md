# Rhythmbox Folder Shuffle — 2.0

Version 2.0 replaces generated playlists with a persistent native folder shuffle queue while retaining grouped playback and independent resume bookmarks.

## Changes

- The toolbar button resumes the saved shuffle without switching the visible page; if no session exists, it starts a new shuffle from the selected Music or ordinary playlist. The sidebar and Tools menu inspect the queue independently.
- Native Folder Shuffle Queue under Library, opened from the sidebar or Tools → View Folder Shuffle Queue.
- Expandable folders based on file URIs, preserving disc/track order and the original path-based tie-breaker; non-local files are excluded.
- The active folder or track is highlighted using GTK theme colors. The full-folder-path option preserves expansion and queue order.
- Resume Shuffle restores the saved track and position. Reshuffle randomizes the original membership. New Shuffle uses the last selected Music or regular playlist's current filtered view.
- Double-click an upcoming folder (or its track) to start its first remaining track, preserving the interrupted folder's remaining tracks and the other folders' relative order. Double-click a played track to revisit history.
- The source has its own native play order, not a generated Rhythmbox playlist. New cycles begin only after the full membership has played.
- State is stored separately in `$XDG_STATE_HOME/rhythmbox-shuffle-state/folder-queue-v2.json` (default: `~/.local/state/...`). The old playlist and legacy state files are left intact for rollback.
- A consistent legacy single-cycle playlist and bookmark can be imported without rewriting the original. Incomplete or ambiguous legacy sessions are left intact rather than guessed. An explicit New Shuffle can create a new 2.0 session.
- Explicit Resume works independently of Session Restore; automatic first-Play restoration requires the corresponding Session Restore compatibility update, which is still awaiting live verification.

## Installation

Close Rhythmbox completely. Clone the repository and copy the entire plugin directory, not just the Python file:

```sh
git clone https://github.com/username227/Rhythmbox-Folder-Shuffle.git folder-shuffle
mkdir -p ~/.local/share/rhythmbox/plugins/foldershuffle
cp -a folder-shuffle/foldershuffle/. ~/.local/share/rhythmbox/plugins/foldershuffle/
```

Restart Rhythmbox with the plugin enabled. Existing system packages and the legacy state are not replaced. Back up an existing user-level plugin directory before copying. To roll back, restore that directory or reinstall the previous 1.x version.

## Manual verification

1. Open the queue from the Library sidebar and Tools. It must be a single native sidebar page.
2. Filter Music to a small collection, start New Shuffle, inspect group and track order, change the Music filters, and confirm normal track endings and Next still advance through the original queue.
3. Use Previous, double-click another folder, and verify that no unplayed tracks are lost.
4. Reshuffle the original membership; New Shuffle should instead reflect the new filters.
5. Interrupt with normal Music, Track Shuffle and Album Shuffle. Resume must restore the same track and time, and subsequent playback must follow the original sequence.
6. Restart Rhythmbox; use Resume Shuffle, then test Session Restore's first Play separately.
7. Try a large library, a temporarily unavailable NAS track, and a one-track collection. Verify the queue remains responsive and legacy state is preserved.

## Automated tests

```sh
python -m compileall -q foldershuffle
python -m unittest discover -s tests -v
```

The pure group engine is tested without GTK, including 40,000 tracks in a complete cycle. Native registration, playback transitions and real audio seek require a live Rhythmbox installation.
