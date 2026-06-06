#!/usr/bin/env node
/**
 * summertimeXdev — music.js
 * Daemon: scans music/ dir, shuffles MP3s, plays one by one, loops.
 * Auto-detects: termux-media-player, mpv, ffplay, aplay
 *
 * Usage: node music.js /path/to/music
 */

'use strict';

const { execSync, spawn } = require('child_process');
const fs   = require('fs');
const path = require('path');

const MUSIC_DIR = process.argv[2] || path.join(__dirname, 'music');

// ── helpers

function getMp3s(dir) {
  if (!fs.existsSync(dir)) return [];
  return fs
    .readdirSync(dir)
    .filter(f => f.toLowerCase().endsWith('.mp3'))
    .map(f => path.join(dir, f));
}

function shuffle(arr) {
  const a = [...arr];
  for (let i = a.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [a[i], a[j]] = [a[j], a[i]];
  }
  return a;
}

function commandExists(cmd) {
  try {
    execSync(`which ${cmd}`, { stdio: 'ignore' });
    return true;
  } catch (_) {
    return false;
  }
}

function detectPlayer() {
  // Each entry: { cmd, args(file) => string[] }
  const candidates = [
    { name: 'mpv',                 args: (f) => ['--really-quiet', '--no-video', f] },
    { name: 'termux-media-player', args: (f) => ['play', f] },
    { name: 'ffplay',              args: (f) => ['-nodisp', '-autoexit', '-loglevel', 'quiet', f] },
    { name: 'aplay',               args: (f) => [f] },
  ];

  for (const c of candidates) {
    if (commandExists(c.name)) return c;
  }
  return null;
}

// ── play one file, resolve when it ends (or errors)

function playFile(file, player) {
  return new Promise((resolve) => {
    const proc = spawn(player.name, player.args(file), {
      stdio: 'ignore',
      detached: false,
    });
    proc.on('close',  resolve);
    proc.on('error',  resolve); // skip broken files silently
  });
}

// ── sleep

function sleep(ms) {
  return new Promise(r => setTimeout(r, ms));
}

// ── main loop

async function main() {
  const player = detectPlayer();
  if (!player) {
    process.stderr.write(
      '[summertimeXdev/music] No audio player found.\n' +
      '  Install one: pkg install mpv  OR  pkg install termux-api\n'
    );
    process.exit(0);
  }

  let files = shuffle(getMp3s(MUSIC_DIR));
  if (files.length === 0) {
    process.stderr.write(
      `[summertimeXdev/music] No MP3 files in ${MUSIC_DIR}\n`
    );
    process.exit(0);
  }

  process.stderr.write(
    `[summertimeXdev/music] ${player.name} detected. ${files.length} track(s) loaded.\n`
  );

  let idx = 0;

  while (true) {
    if (idx >= files.length) {
      // Rescan + reshuffle on each loop so newly added files are picked up
      files = shuffle(getMp3s(MUSIC_DIR));
      idx = 0;
      if (files.length === 0) {
        await sleep(5000);
        continue;
      }
    }

    const file = files[idx];
    // Verify file still exists before playing
    if (fs.existsSync(file)) {
      await playFile(file, player);
    }
    idx++;
  }
}

// ── graceful shutdown

process.on('SIGINT',  () => process.exit(0));
process.on('SIGTERM', () => process.exit(0));

main().catch(err => {
  process.stderr.write(`[summertimeXdev/music] Fatal: ${err.message}\n`);
  process.exit(1);
});
