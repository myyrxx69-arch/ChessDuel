#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_project.py - generates the complete ChessDuel mod project (Minecraft 1.21.1, Forge 52.0.16, Java 21)
and packs it into ChessDuel-1.21.1.zip (including .github/workflows/build.yml for GitHub Actions).

Usage:  python3 build_project.py
Output: ./ChessDuel-1.21.1/ (project folder) and ./ChessDuel-1.21.1.zip
"""

import json
import math
import os
import shutil
import struct
import sys
import zipfile
import zlib

PROJECT_DIR = "ChessDuel-1.21.1"
ZIP_NAME = "ChessDuel-1.21.1.zip"
MOD_ID = "chessduel"
JAVA_ROOT = "src/main/java/com/chessduel"
ASSETS = "src/main/resources/assets/" + MOD_ID

FILES = {}


def add(path, content):
    FILES[path] = content.lstrip("\n")


# ----------------------------------------------------------------------------------------------
# Gradle / Forge / GitHub files
# ----------------------------------------------------------------------------------------------

add("gradle.properties", r"""
org.gradle.jvmargs=-Xmx3G
org.gradle.daemon=false
org.gradle.parallel=true
org.gradle.caching=true

minecraft_version=1.21.1
minecraft_version_range=[1.21.1,1.22)
forge_version=52.0.16
forge_version_range=[52,)
loader_version_range=[52,)

mapping_channel=official
mapping_version=1.21.1

mod_id=chessduel
mod_name=ChessDuel
mod_license=MIT
mod_version=1.0.0
mod_group_id=com.chessduel
mod_authors=ChessDuel Team
mod_description=Every attack on a mob turns into a chess duel. The stronger the mob, the stronger its chess AI.
""")

add("settings.gradle", r"""
pluginManagement {
    repositories {
        gradlePluginPortal()
        maven {
            name = 'MinecraftForge'
            url = 'https://maven.minecraftforge.net/'
        }
    }
}

plugins {
    id 'org.gradle.toolchains.foojay-resolver-convention' version '0.7.0'
}

rootProject.name = 'ChessDuel'
""")

add("build.gradle", r"""
plugins {
    id 'eclipse'
    id 'idea'
    id 'maven-publish'
    id 'net.minecraftforge.gradle' version '[6.0.24,6.2)'
}

version = mod_version
group = mod_group_id

base {
    archivesName = mod_id
}

java.toolchain.languageVersion = JavaLanguageVersion.of(21)

minecraft {
    mappings channel: mapping_channel, version: mapping_version
    copyIdeResources = true

    runs {
        configureEach {
            workingDirectory project.file('run')
            property 'forge.logging.markers', 'REGISTRIES'
            property 'forge.logging.console.level', 'debug'
            mods {
                "${mod_id}" {
                    source sourceSets.main
                }
            }
        }

        client {
            property 'forge.enabledGameTestNamespaces', mod_id
        }

        server {
            property 'forge.enabledGameTestNamespaces', mod_id
            args '--nogui'
        }
    }
}

sourceSets.main.resources { srcDir 'src/generated/resources' }

dependencies {
    minecraft "net.minecraftforge:forge:${minecraft_version}-${forge_version}"
}

tasks.named('processResources', ProcessResources).configure {
    var replaceProperties = [
            minecraft_version      : minecraft_version,
            minecraft_version_range: minecraft_version_range,
            forge_version          : forge_version,
            forge_version_range    : forge_version_range,
            loader_version_range   : loader_version_range,
            mod_id                 : mod_id,
            mod_name               : mod_name,
            mod_license            : mod_license,
            mod_version            : mod_version,
            mod_authors            : mod_authors,
            mod_description        : mod_description
    ]
    inputs.properties replaceProperties

    filesMatching(['META-INF/mods.toml', 'pack.mcmeta']) {
        expand replaceProperties + [project: project]
    }
}

tasks.named('jar', Jar).configure {
    manifest {
        attributes([
                'Specification-Title'     : mod_id,
                'Specification-Vendor'    : mod_authors,
                'Specification-Version'   : '1',
                'Implementation-Title'    : project.name,
                'Implementation-Version'  : project.jar.archiveVersion,
                'Implementation-Vendor'   : mod_authors
        ])
    }
    finalizedBy 'reobfJar'
}

tasks.withType(JavaCompile).configureEach {
    options.encoding = 'UTF-8'
}
""")

add("src/main/resources/META-INF/mods.toml", r"""
modLoader="javafml"
loaderVersion="${loader_version_range}"
license="${mod_license}"

[[mods]]
modId="${mod_id}"
version="${mod_version}"
displayName="${mod_name}"
authors="${mod_authors}"
description='''${mod_description}'''

[[dependencies.${mod_id}]]
    modId="forge"
    mandatory=true
    versionRange="${forge_version_range}"
    ordering="NONE"
    side="BOTH"

[[dependencies.${mod_id}]]
    modId="minecraft"
    mandatory=true
    versionRange="${minecraft_version_range}"
    ordering="NONE"
    side="BOTH"
""")

add("src/main/resources/pack.mcmeta", r"""
{
  "pack": {
    "description": "ChessDuel resources",
    "pack_format": 34
  }
}
""")

add(".github/workflows/build.yml", r"""
name: Build ChessDuel

on:
  push:
    branches: [ main, master ]
  pull_request:
  workflow_dispatch:

jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout
        uses: actions/checkout@v4

      - name: Set up JDK 21
        uses: actions/setup-java@v4
        with:
          distribution: temurin
          java-version: '21'

      - name: Set up Gradle
        uses: gradle/actions/setup-gradle@v4
        with:
          gradle-version: '8.12.1'

      - name: Build mod jar
        run: gradle build --no-daemon --stacktrace

      - name: Upload jar
        uses: actions/upload-artifact@v4
        with:
          name: ChessDuel-1.21.1
          path: build/libs/*.jar
          if-no-files-found: error
""")

add(".gitignore", r"""
.gradle/
build/
run/
out/
.idea/
*.iml
*.ipr
*.iws
.vscode/
.classpath
.project
.settings/
eclipse/
""")

add("README.md", r"""
# ChessDuel (Minecraft 1.21.1, Forge 52.0.16, Java 21)

Every attack on a mob is cancelled and turns into a chess duel instead.
Win - the mob dies (with normal loot and XP). Lose or resign - you die. Draw - nobody dies, the mob needs a short rest.

The strength of the mob's chess AI (Minimax + alpha-beta + piece-square tables) depends on the mob:

| Level | Name | Mobs | Search depth |
|-------|------|------|--------------|
| 1 | Novice | sheep, cow, chicken, pig, villager and other peaceful mobs | 1 (+ random blunders) |
| 2 | Amateur | zombie, skeleton, spider, creeper and ordinary hostile mobs | 2 |
| 3 | Advanced | enderman, witch, ravager, piglin brute, blaze, guardian, evoker ... | 3 + quiescence |
| 4 | Grandmaster | warden, wither, ender dragon, elder guardian, any mob with max health >= 100 | up to 5 (iterative deepening, ~4 s) |

## Build

GitHub Actions: push this folder to a GitHub repository - `.github/workflows/build.yml` builds the jar
(artifact `ChessDuel-1.21.1`, file `build/libs/chessduel-1.0.0.jar`).

Locally (Java 21 + Gradle 8.12.1 installed): `gradle build`.
(The Gradle wrapper jar is not shipped; run `gradle wrapper --gradle-version 8.12.1` once if you want one.)

## Notes

* All chess logic and the win/lose result are decided on the server; the client only shows the board.
* ESC is blocked during a duel; the only way out is the "Resign" button (counts as a defeat).
* In single player the screen pauses the game; on a server the target mob (and mobs within 16 blocks) are frozen
  (NoAI, NoGravity, zero velocity, damage from outside is blocked) until the game ends.
""")

# ----------------------------------------------------------------------------------------------
# Language files
# ----------------------------------------------------------------------------------------------

LANG_EN = {
    "chessduel.title": "Chess Duel",
    "chessduel.coin.title": "Heads or Tails?",
    "chessduel.coin.subtitle": "The winner of the toss plays White and moves first",
    "chessduel.coin.heads": "Heads",
    "chessduel.coin.tails": "Tails",
    "chessduel.coin.random": "Random",
    "chessduel.coin.heads.short": "H",
    "chessduel.coin.tails.short": "T",
    "chessduel.coin.flipping": "The coin is in the air...",
    "chessduel.coin.result.heads": "It is Heads!",
    "chessduel.coin.result.tails": "It is Tails!",
    "chessduel.coin.you_white": "You won the toss: you play White",
    "chessduel.coin.you_black": "You lost the toss: you play Black",
    "chessduel.side.white": "White",
    "chessduel.side.black": "Black",
    "chessduel.you_play": "You play: %s",
    "chessduel.opponent": "Opponent",
    "chessduel.health": "Health: %s / %s",
    "chessduel.level": "Level %s: %s",
    "chessduel.level.1": "Novice",
    "chessduel.level.2": "Amateur",
    "chessduel.level.3": "Advanced",
    "chessduel.level.4": "Grandmaster",
    "chessduel.move": "Move %s",
    "chessduel.status.your_turn": "Your move",
    "chessduel.status.thinking": "The opponent is thinking...",
    "chessduel.status.waiting": "Waiting...",
    "chessduel.status.check": "Check!",
    "chessduel.button.resign": "Resign",
    "chessduel.button.close": "Close",
    "chessduel.promotion.title": "Promote the pawn to:",
    "chessduel.end.win": "Victory!",
    "chessduel.end.loss": "Defeat",
    "chessduel.end.draw": "Draw",
    "chessduel.end.aborted": "Duel interrupted",
    "chessduel.reason.checkmate": "Checkmate",
    "chessduel.reason.stalemate": "Stalemate",
    "chessduel.reason.insufficient": "Insufficient material",
    "chessduel.reason.repetition": "Threefold repetition",
    "chessduel.reason.fifty": "Fifty-move rule",
    "chessduel.reason.resign": "You resigned",
    "chessduel.reason.aborted": "The duel could not continue",
    "chessduel.message.cooldown": "%s is not ready for another duel yet",
}

LANG_RU = {
    "chessduel.title": "Шахматная дуэль",
    "chessduel.coin.title": "Орёл или Решка?",
    "chessduel.coin.subtitle": "Победитель жеребьёвки играет Белыми и ходит первым",
    "chessduel.coin.heads": "Орёл",
    "chessduel.coin.tails": "Решка",
    "chessduel.coin.random": "Случайно",
    "chessduel.coin.heads.short": "О",
    "chessduel.coin.tails.short": "Р",
    "chessduel.coin.flipping": "Монета в воздухе...",
    "chessduel.coin.result.heads": "Выпал Орёл!",
    "chessduel.coin.result.tails": "Выпала Решка!",
    "chessduel.coin.you_white": "Вы выиграли жеребьёвку: вы играете Белыми",
    "chessduel.coin.you_black": "Вы проиграли жеребьёвку: вы играете Чёрными",
    "chessduel.side.white": "Белые",
    "chessduel.side.black": "Чёрные",
    "chessduel.you_play": "Вы играете: %s",
    "chessduel.opponent": "Соперник",
    "chessduel.health": "Здоровье: %s / %s",
    "chessduel.level": "Уровень %s: %s",
    "chessduel.level.1": "Новичок",
    "chessduel.level.2": "Любитель",
    "chessduel.level.3": "Продвинутый",
    "chessduel.level.4": "Гроссмейстер",
    "chessduel.move": "Ход %s",
    "chessduel.status.your_turn": "Ваш ход",
    "chessduel.status.thinking": "Соперник думает...",
    "chessduel.status.waiting": "Ожидание...",
    "chessduel.status.check": "Шах!",
    "chessduel.button.resign": "Сдаться",
    "chessduel.button.close": "Закрыть",
    "chessduel.promotion.title": "Превратить пешку в:",
    "chessduel.end.win": "Победа!",
    "chessduel.end.loss": "Поражение",
    "chessduel.end.draw": "Ничья",
    "chessduel.end.aborted": "Дуэль прервана",
    "chessduel.reason.checkmate": "Мат",
    "chessduel.reason.stalemate": "Пат",
    "chessduel.reason.insufficient": "Недостаточно материала",
    "chessduel.reason.repetition": "Троекратное повторение",
    "chessduel.reason.fifty": "Правило 50 ходов",
    "chessduel.reason.resign": "Вы сдались",
    "chessduel.reason.aborted": "Дуэль не может продолжаться",
    "chessduel.message.cooldown": "%s ещё не готов к новой дуэли",
}

add(ASSETS + "/lang/en_us.json", json.dumps(LANG_EN, ensure_ascii=False, indent=2) + "\n")
add(ASSETS + "/lang/ru_ru.json", json.dumps(LANG_RU, ensure_ascii=False, indent=2) + "\n")

# ----------------------------------------------------------------------------------------------
# Java: chess engine
# ----------------------------------------------------------------------------------------------

add(JAVA_ROOT + "/chess/Board.java", r"""
package com.chessduel.chess;

import java.util.Arrays;

/**
 * Mailbox chess board. Square index = rank * 8 + file (a1 = 0, h1 = 7, a8 = 56, h8 = 63).
 * White pieces are positive numbers, black pieces are negative numbers.
 * Moves are encoded as ints: from | to << 6 | promotionPieceType << 12.
 */
public final class Board {
    public static final int EMPTY = 0;
    public static final int PAWN = 1;
    public static final int KNIGHT = 2;
    public static final int BISHOP = 3;
    public static final int ROOK = 4;
    public static final int QUEEN = 5;
    public static final int KING = 6;

    public static final int CASTLE_WK = 1;
    public static final int CASTLE_WQ = 2;
    public static final int CASTLE_BK = 4;
    public static final int CASTLE_BQ = 8;

    public static final String START_FEN = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1";

    // directions: 0 north, 1 south, 2 east, 3 west, 4 north-east, 5 north-west, 6 south-east, 7 south-west
    private static final int[] DIR_RANK = {1, -1, 0, 0, 1, 1, -1, -1};
    private static final int[] DIR_FILE = {0, 0, 1, -1, 1, -1, 1, -1};
    private static final int[] KNIGHT_RANK = {1, 2, 2, 1, -1, -2, -2, -1};
    private static final int[] KNIGHT_FILE = {2, 1, -1, -2, -2, -1, 1, 2};

    static final int[][] KNIGHT_TARGETS = new int[64][];
    static final int[][] KING_TARGETS = new int[64][];
    static final int[][][] RAYS = new int[64][8][];
    private static final int[] CASTLE_MASK = new int[64];

    static {
        for (int s = 0; s < 64; s++) {
            int r = s >> 3;
            int f = s & 7;
            int[] tmp = new int[8];
            int n = 0;
            for (int i = 0; i < 8; i++) {
                int nr = r + KNIGHT_RANK[i];
                int nf = f + KNIGHT_FILE[i];
                if (nr >= 0 && nr < 8 && nf >= 0 && nf < 8) {
                    tmp[n++] = nr * 8 + nf;
                }
            }
            KNIGHT_TARGETS[s] = Arrays.copyOf(tmp, n);
            n = 0;
            for (int i = 0; i < 8; i++) {
                int nr = r + DIR_RANK[i];
                int nf = f + DIR_FILE[i];
                if (nr >= 0 && nr < 8 && nf >= 0 && nf < 8) {
                    tmp[n++] = nr * 8 + nf;
                }
            }
            KING_TARGETS[s] = Arrays.copyOf(tmp, n);
            for (int d = 0; d < 8; d++) {
                int[] ray = new int[7];
                int len = 0;
                int nr = r + DIR_RANK[d];
                int nf = f + DIR_FILE[d];
                while (nr >= 0 && nr < 8 && nf >= 0 && nf < 8) {
                    ray[len++] = nr * 8 + nf;
                    nr += DIR_RANK[d];
                    nf += DIR_FILE[d];
                }
                RAYS[s][d] = Arrays.copyOf(ray, len);
            }
        }
        Arrays.fill(CASTLE_MASK, 15);
        CASTLE_MASK[0] = 15 & ~CASTLE_WQ;
        CASTLE_MASK[4] = 15 & ~(CASTLE_WK | CASTLE_WQ);
        CASTLE_MASK[7] = 15 & ~CASTLE_WK;
        CASTLE_MASK[56] = 15 & ~CASTLE_BQ;
        CASTLE_MASK[60] = 15 & ~(CASTLE_BK | CASTLE_BQ);
        CASTLE_MASK[63] = 15 & ~CASTLE_BK;
    }

    public final int[] squares = new int[64];
    public boolean whiteToMove = true;
    public int castling;
    public int epSquare = -1;
    public int halfmoveClock;
    public int fullmoveNumber = 1;
    private final int[] kingSquare = {4, 60};

    private int ply;
    private int[] undoMove = new int[256];
    private int[] undoCaptured = new int[256];
    private int[] undoCastling = new int[256];
    private int[] undoEp = new int[256];
    private int[] undoHalf = new int[256];

    public Board() {
    }

    public static Board startPosition() {
        return fromFen(START_FEN);
    }

    // ------------------------------------------------------------------ move encoding

    public static int encode(int from, int to, int promotion) {
        return from | (to << 6) | (promotion << 12);
    }

    public static int from(int move) {
        return move & 63;
    }

    public static int to(int move) {
        return (move >> 6) & 63;
    }

    public static int promotion(int move) {
        return (move >> 12) & 7;
    }

    public static String squareName(int sq) {
        return "" + (char) ('a' + (sq & 7)) + (char) ('1' + (sq >> 3));
    }

    public static String moveToString(int move) {
        String s = squareName(from(move)) + squareName(to(move));
        int p = promotion(move);
        if (p != 0) {
            s += "?nbrq".charAt(p - 1 + 1 > 5 ? 5 : p - 1 + 1 - 0);
        }
        return s;
    }

    public int kingSquare(boolean white) {
        return kingSquare[white ? 0 : 1];
    }

    // ------------------------------------------------------------------ copy / FEN

    public Board copy() {
        Board b = new Board();
        System.arraycopy(squares, 0, b.squares, 0, 64);
        b.whiteToMove = whiteToMove;
        b.castling = castling;
        b.epSquare = epSquare;
        b.halfmoveClock = halfmoveClock;
        b.fullmoveNumber = fullmoveNumber;
        b.kingSquare[0] = kingSquare[0];
        b.kingSquare[1] = kingSquare[1];
        return b;
    }

    public static Board fromFen(String fen) {
        Board b = new Board();
        String[] parts = fen.trim().split("\\s+");
        String[] ranks = parts[0].split("/");
        for (int i = 0; i < 8; i++) {
            int rank = 7 - i;
            int file = 0;
            for (char c : ranks[i].toCharArray()) {
                if (c >= '1' && c <= '8') {
                    file += c - '0';
                } else {
                    int sign = Character.isUpperCase(c) ? 1 : -1;
                    int type;
                    switch (Character.toLowerCase(c)) {
                        case 'p': type = PAWN; break;
                        case 'n': type = KNIGHT; break;
                        case 'b': type = BISHOP; break;
                        case 'r': type = ROOK; break;
                        case 'q': type = QUEEN; break;
                        default: type = KING; break;
                    }
                    int sq = rank * 8 + file;
                    b.squares[sq] = sign * type;
                    if (type == KING) {
                        b.kingSquare[sign > 0 ? 0 : 1] = sq;
                    }
                    file++;
                }
            }
        }
        b.whiteToMove = parts.length < 2 || parts[1].equals("w");
        b.castling = 0;
        if (parts.length > 2) {
            for (char c : parts[2].toCharArray()) {
                if (c == 'K') b.castling |= CASTLE_WK;
                if (c == 'Q') b.castling |= CASTLE_WQ;
                if (c == 'k') b.castling |= CASTLE_BK;
                if (c == 'q') b.castling |= CASTLE_BQ;
            }
        }
        b.epSquare = -1;
        if (parts.length > 3 && parts[3].length() == 2) {
            b.epSquare = (parts[3].charAt(1) - '1') * 8 + (parts[3].charAt(0) - 'a');
        }
        b.halfmoveClock = parts.length > 4 ? Integer.parseInt(parts[4]) : 0;
        b.fullmoveNumber = parts.length > 5 ? Integer.parseInt(parts[5]) : 1;
        return b;
    }

    private void appendPlacement(StringBuilder sb) {
        for (int rank = 7; rank >= 0; rank--) {
            int empty = 0;
            for (int file = 0; file < 8; file++) {
                int p = squares[rank * 8 + file];
                if (p == 0) {
                    empty++;
                    continue;
                }
                if (empty > 0) {
                    sb.append(empty);
                    empty = 0;
                }
                char c = "pnbrqk".charAt(Math.abs(p) - 1);
                sb.append(p > 0 ? Character.toUpperCase(c) : c);
            }
            if (empty > 0) {
                sb.append(empty);
            }
            if (rank > 0) {
                sb.append('/');
            }
        }
    }

    private void appendCastling(StringBuilder sb) {
        if (castling == 0) {
            sb.append('-');
            return;
        }
        if ((castling & CASTLE_WK) != 0) sb.append('K');
        if ((castling & CASTLE_WQ) != 0) sb.append('Q');
        if ((castling & CASTLE_BK) != 0) sb.append('k');
        if ((castling & CASTLE_BQ) != 0) sb.append('q');
    }

    public String toFen() {
        StringBuilder sb = new StringBuilder();
        appendPlacement(sb);
        sb.append(whiteToMove ? " w " : " b ");
        appendCastling(sb);
        sb.append(' ');
        sb.append(epSquare >= 0 ? squareName(epSquare) : "-");
        sb.append(' ').append(halfmoveClock).append(' ').append(fullmoveNumber);
        return sb.toString();
    }

    /** Key used for threefold repetition detection (en passant only counts if a pawn could capture). */
    public String positionKey() {
        StringBuilder sb = new StringBuilder();
        appendPlacement(sb);
        sb.append(whiteToMove ? " w " : " b ");
        appendCastling(sb);
        sb.append(' ');
        sb.append(epCapturePossible() ? squareName(epSquare) : "-");
        return sb.toString();
    }

    private boolean epCapturePossible() {
        if (epSquare < 0) {
            return false;
        }
        int f = epSquare & 7;
        int own = whiteToMove ? PAWN : -PAWN;
        int base = whiteToMove ? epSquare - 8 : epSquare + 8;
        if (f > 0 && squares[base - 1] == own) return true;
        return f < 7 && squares[base + 1] == own;
    }

    // ------------------------------------------------------------------ attacks

    public boolean isAttacked(int sq, boolean byWhite) {
        int r = sq >> 3;
        int f = sq & 7;
        int sign = byWhite ? 1 : -1;
        int pr = byWhite ? r - 1 : r + 1;
        if (pr >= 0 && pr < 8) {
            if (f > 0 && squares[pr * 8 + f - 1] == sign * PAWN) return true;
            if (f < 7 && squares[pr * 8 + f + 1] == sign * PAWN) return true;
        }
        for (int t : KNIGHT_TARGETS[sq]) {
            if (squares[t] == sign * KNIGHT) return true;
        }
        for (int t : KING_TARGETS[sq]) {
            if (squares[t] == sign * KING) return true;
        }
        for (int d = 0; d < 8; d++) {
            for (int t : RAYS[sq][d]) {
                int p = squares[t];
                if (p == 0) continue;
                if (p * sign > 0) {
                    int type = Math.abs(p);
                    if (type == QUEEN || (d < 4 ? type == ROOK : type == BISHOP)) return true;
                }
                break;
            }
        }
        return false;
    }

    public boolean isInCheck(boolean white) {
        return isAttacked(kingSquare[white ? 0 : 1], !white);
    }

    // ------------------------------------------------------------------ move generation

    /** Generates pseudo-legal moves (may leave the king in check). Returns the number of moves. */
    public int generate(int[] out, boolean capturesOnly) {
        int n = 0;
        int sign = whiteToMove ? 1 : -1;
        for (int from = 0; from < 64; from++) {
            int p = squares[from];
            if (p * sign <= 0) continue;
            int type = Math.abs(p);
            switch (type) {
                case PAWN:
                    n = generatePawn(out, n, from, sign, capturesOnly);
                    break;
                case KNIGHT:
                    for (int t : KNIGHT_TARGETS[from]) {
                        int q = squares[t];
                        if (q == 0) {
                            if (!capturesOnly) out[n++] = encode(from, t, 0);
                        } else if (q * sign < 0) {
                            out[n++] = encode(from, t, 0);
                        }
                    }
                    break;
                case KING:
                    for (int t : KING_TARGETS[from]) {
                        int q = squares[t];
                        if (q == 0) {
                            if (!capturesOnly) out[n++] = encode(from, t, 0);
                        } else if (q * sign < 0) {
                            out[n++] = encode(from, t, 0);
                        }
                    }
                    if (!capturesOnly) {
                        n = generateCastling(out, n, from, sign);
                    }
                    break;
                default: {
                    int dStart = type == BISHOP ? 4 : 0;
                    int dEnd = type == ROOK ? 4 : 8;
                    for (int d = dStart; d < dEnd; d++) {
                        for (int t : RAYS[from][d]) {
                            int q = squares[t];
                            if (q == 0) {
                                if (!capturesOnly) out[n++] = encode(from, t, 0);
                                continue;
                            }
                            if (q * sign < 0) out[n++] = encode(from, t, 0);
                            break;
                        }
                    }
                    break;
                }
            }
        }
        return n;
    }

    private int generatePawn(int[] out, int n, int from, int sign, boolean capturesOnly) {
        int r = from >> 3;
        int f = from & 7;
        int promoRank = sign > 0 ? 7 : 0;
        int startRank = sign > 0 ? 1 : 6;
        int nr = r + sign;
        int to = nr * 8 + f;
        if (squares[to] == 0) {
            if (nr == promoRank) {
                if (capturesOnly) {
                    out[n++] = encode(from, to, QUEEN);
                } else {
                    out[n++] = encode(from, to, QUEEN);
                    out[n++] = encode(from, to, ROOK);
                    out[n++] = encode(from, to, BISHOP);
                    out[n++] = encode(from, to, KNIGHT);
                }
            } else if (!capturesOnly) {
                out[n++] = encode(from, to, 0);
                if (r == startRank && squares[to + 8 * sign] == 0) {
                    out[n++] = encode(from, to + 8 * sign, 0);
                }
            }
        }
        for (int df = -1; df <= 1; df += 2) {
            int nf = f + df;
            if (nf < 0 || nf > 7) continue;
            int t = nr * 8 + nf;
            int q = squares[t];
            if (q * sign < 0) {
                if (nr == promoRank) {
                    out[n++] = encode(from, t, QUEEN);
                    out[n++] = encode(from, t, ROOK);
                    out[n++] = encode(from, t, BISHOP);
                    out[n++] = encode(from, t, KNIGHT);
                } else {
                    out[n++] = encode(from, t, 0);
                }
            } else if (q == 0 && t == epSquare) {
                out[n++] = encode(from, t, 0);
            }
        }
        return n;
    }

    private int generateCastling(int[] out, int n, int from, int sign) {
        if (sign > 0 && from == 4) {
            if ((castling & CASTLE_WK) != 0 && squares[5] == 0 && squares[6] == 0 && squares[7] == ROOK
                    && !isAttacked(4, false) && !isAttacked(5, false) && !isAttacked(6, false)) {
                out[n++] = encode(4, 6, 0);
            }
            if ((castling & CASTLE_WQ) != 0 && squares[1] == 0 && squares[2] == 0 && squares[3] == 0 && squares[0] == ROOK
                    && !isAttacked(4, false) && !isAttacked(3, false) && !isAttacked(2, false)) {
                out[n++] = encode(4, 2, 0);
            }
        } else if (sign < 0 && from == 60) {
            if ((castling & CASTLE_BK) != 0 && squares[61] == 0 && squares[62] == 0 && squares[63] == -ROOK
                    && !isAttacked(60, true) && !isAttacked(61, true) && !isAttacked(62, true)) {
                out[n++] = encode(60, 62, 0);
            }
            if ((castling & CASTLE_BQ) != 0 && squares[57] == 0 && squares[58] == 0 && squares[59] == 0 && squares[56] == -ROOK
                    && !isAttacked(60, true) && !isAttacked(59, true) && !isAttacked(58, true)) {
                out[n++] = encode(60, 58, 0);
            }
        }
        return n;
    }

    /** Fully legal moves of the side to move. Returns the number of moves written to {@code out}. */
    public int legalMoves(int[] out) {
        int[] pseudo = new int[256];
        int n = generate(pseudo, false);
        int count = 0;
        boolean mover = whiteToMove;
        for (int i = 0; i < n; i++) {
            makeMove(pseudo[i]);
            if (!isAttacked(kingSquare[mover ? 0 : 1], !mover)) {
                out[count++] = pseudo[i];
            }
            unmakeMove();
        }
        return count;
    }

    // ------------------------------------------------------------------ make / unmake

    private void growUndo() {
        int size = undoMove.length * 2;
        undoMove = Arrays.copyOf(undoMove, size);
        undoCaptured = Arrays.copyOf(undoCaptured, size);
        undoCastling = Arrays.copyOf(undoCastling, size);
        undoEp = Arrays.copyOf(undoEp, size);
        undoHalf = Arrays.copyOf(undoHalf, size);
    }

    public void makeMove(int m) {
        if (ply == undoMove.length) {
            growUndo();
        }
        int from = from(m);
        int to = to(m);
        int promo = promotion(m);
        int piece = squares[from];
        int sign = whiteToMove ? 1 : -1;
        int type = piece * sign;
        int captured = squares[to];
        undoMove[ply] = m;
        undoCastling[ply] = castling;
        undoEp[ply] = epSquare;
        undoHalf[ply] = halfmoveClock;
        boolean pawnMove = type == PAWN;
        boolean capture = captured != 0;
        squares[from] = 0;
        squares[to] = piece;
        if (pawnMove && to == epSquare && (from & 7) != (to & 7) && captured == 0) {
            int capSq = to - 8 * sign;
            captured = squares[capSq];
            squares[capSq] = 0;
            capture = true;
        }
        undoCaptured[ply] = captured;
        if (promo != 0) {
            squares[to] = sign * promo;
        }
        if (type == KING) {
            kingSquare[whiteToMove ? 0 : 1] = to;
            if (to - from == 2) {
                squares[from + 1] = squares[from + 3];
                squares[from + 3] = 0;
            } else if (from - to == 2) {
                squares[from - 1] = squares[from - 4];
                squares[from - 4] = 0;
            }
        }
        castling &= CASTLE_MASK[from] & CASTLE_MASK[to];
        epSquare = (pawnMove && Math.abs(to - from) == 16) ? (from + to) / 2 : -1;
        halfmoveClock = (pawnMove || capture) ? 0 : halfmoveClock + 1;
        if (!whiteToMove) {
            fullmoveNumber++;
        }
        whiteToMove = !whiteToMove;
        ply++;
    }

    public void unmakeMove() {
        ply--;
        int m = undoMove[ply];
        whiteToMove = !whiteToMove;
        int sign = whiteToMove ? 1 : -1;
        int from = from(m);
        int to = to(m);
        int promo = promotion(m);
        int piece = squares[to];
        if (promo != 0) {
            piece = sign * PAWN;
        }
        int type = piece * sign;
        int captured = undoCaptured[ply];
        squares[from] = piece;
        squares[to] = 0;
        if (type == PAWN && to == undoEp[ply] && (from & 7) != (to & 7)) {
            squares[to - 8 * sign] = captured;
        } else {
            squares[to] = captured;
        }
        if (type == KING) {
            kingSquare[whiteToMove ? 0 : 1] = from;
            if (to - from == 2) {
                squares[from + 3] = squares[from + 1];
                squares[from + 1] = 0;
            } else if (from - to == 2) {
                squares[from - 4] = squares[from - 1];
                squares[from - 1] = 0;
            }
        }
        castling = undoCastling[ply];
        epSquare = undoEp[ply];
        halfmoveClock = undoHalf[ply];
        if (!whiteToMove) {
            fullmoveNumber--;
        }
    }

    // ------------------------------------------------------------------ misc rules

    public boolean isInsufficientMaterial() {
        int knights = 0;
        int lightBishops = 0;
        int darkBishops = 0;
        for (int s = 0; s < 64; s++) {
            int p = Math.abs(squares[s]);
            if (p == PAWN || p == ROOK || p == QUEEN) {
                return false;
            }
            if (p == KNIGHT) {
                knights++;
            } else if (p == BISHOP) {
                if ((((s >> 3) + (s & 7)) & 1) == 0) {
                    darkBishops++;
                } else {
                    lightBishops++;
                }
            }
        }
        int minors = knights + lightBishops + darkBishops;
        if (minors <= 1) {
            return true;
        }
        return knights == 0 && (lightBishops == 0 || darkBishops == 0);
    }
}
""")

add(JAVA_ROOT + "/chess/ChessGame.java", r"""
package com.chessduel.chess;

import java.util.ArrayList;
import java.util.List;

/** A full chess game: board + history + automatic detection of mate, stalemate and draws. */
public final class ChessGame {
    public enum Status {
        ONGOING, WHITE_WINS, BLACK_WINS, STALEMATE, INSUFFICIENT_MATERIAL, THREEFOLD_REPETITION, FIFTY_MOVE_RULE;

        public boolean isOver() {
            return this != ONGOING;
        }

        public boolean isDraw() {
            return this != ONGOING && this != WHITE_WINS && this != BLACK_WINS;
        }
    }

    private final Board board = Board.startPosition();
    private final List<String> history = new ArrayList<>();
    private Status status = Status.ONGOING;
    private int lastFrom = -1;
    private int lastTo = -1;

    public ChessGame() {
        history.add(board.positionKey());
        updateStatus();
    }

    public Board board() {
        return board;
    }

    public Status status() {
        return status;
    }

    public int lastFrom() {
        return lastFrom;
    }

    public int lastTo() {
        return lastTo;
    }

    /** Plays a move given by squares; promotion is a piece type (2..5) or 0 (queen is used when needed). */
    public boolean play(int from, int to, int promotion) {
        if (status != Status.ONGOING) {
            return false;
        }
        int[] moves = new int[256];
        int n = board.legalMoves(moves);
        int wanted = (promotion >= Board.KNIGHT && promotion <= Board.QUEEN) ? promotion : Board.QUEEN;
        for (int i = 0; i < n; i++) {
            int m = moves[i];
            if (Board.from(m) != from || Board.to(m) != to) {
                continue;
            }
            int mp = Board.promotion(m);
            if (mp == 0 || mp == wanted) {
                applyMove(m);
                return true;
            }
        }
        return false;
    }

    /** Plays an already encoded move if it is legal. */
    public boolean playMove(int move) {
        if (status != Status.ONGOING) {
            return false;
        }
        int[] moves = new int[256];
        int n = board.legalMoves(moves);
        for (int i = 0; i < n; i++) {
            if (moves[i] == move) {
                applyMove(move);
                return true;
            }
        }
        return false;
    }

    /** First legal move of the side to move or 0 when there is none. */
    public int anyLegalMove() {
        int[] moves = new int[256];
        int n = board.legalMoves(moves);
        return n == 0 ? 0 : moves[0];
    }

    private void applyMove(int m) {
        board.makeMove(m);
        lastFrom = Board.from(m);
        lastTo = Board.to(m);
        history.add(board.positionKey());
        updateStatus();
    }

    private void updateStatus() {
        int[] moves = new int[256];
        int n = board.legalMoves(moves);
        if (n == 0) {
            if (board.isInCheck(board.whiteToMove)) {
                status = board.whiteToMove ? Status.BLACK_WINS : Status.WHITE_WINS;
            } else {
                status = Status.STALEMATE;
            }
            return;
        }
        if (board.isInsufficientMaterial()) {
            status = Status.INSUFFICIENT_MATERIAL;
            return;
        }
        String key = history.get(history.size() - 1);
        int count = 0;
        for (String k : history) {
            if (k.equals(key)) {
                count++;
            }
        }
        if (count >= 3) {
            status = Status.THREEFOLD_REPETITION;
            return;
        }
        if (board.halfmoveClock >= 100) {
            status = Status.FIFTY_MOVE_RULE;
            return;
        }
        status = Status.ONGOING;
    }
}
""")

add(JAVA_ROOT + "/chess/ChessAI.java", r"""
package com.chessduel.chess;

import java.util.Random;

/**
 * Minimax (negamax) with alpha-beta pruning and piece-square tables.
 * Level 1: depth 1 with random blunders. Level 2: depth 2. Level 3: depth 3 + quiescence + king safety.
 * Level 4: iterative deepening up to depth 5 (time limited), check extensions, quiescence, passed pawns,
 * king tropism, mop-up evaluation in endgames and contempt for draws (aggressive play).
 */
public final class ChessAI {
    private static final int INF = 1_000_000;
    private static final int MATE = 100_000;
    private static final int MAX_PLY = 64;

    private static final int[] VALUE = {0, 100, 320, 330, 500, 900, 0};

    private static final int[] PAWN_T = {
            0, 0, 0, 0, 0, 0, 0, 0,
            50, 50, 50, 50, 50, 50, 50, 50,
            10, 10, 20, 30, 30, 20, 10, 10,
            5, 5, 10, 25, 25, 10, 5, 5,
            0, 0, 0, 20, 20, 0, 0, 0,
            5, -5, -10, 0, 0, -10, -5, 5,
            5, 10, 10, -20, -20, 10, 10, 5,
            0, 0, 0, 0, 0, 0, 0, 0};
    private static final int[] KNIGHT_T = {
            -50, -40, -30, -30, -30, -30, -40, -50,
            -40, -20, 0, 0, 0, 0, -20, -40,
            -30, 0, 10, 15, 15, 10, 0, -30,
            -30, 5, 15, 20, 20, 15, 5, -30,
            -30, 0, 15, 20, 20, 15, 0, -30,
            -30, 5, 10, 15, 15, 10, 5, -30,
            -40, -20, 0, 5, 5, 0, -20, -40,
            -50, -40, -30, -30, -30, -30, -40, -50};
    private static final int[] BISHOP_T = {
            -20, -10, -10, -10, -10, -10, -10, -20,
            -10, 0, 0, 0, 0, 0, 0, -10,
            -10, 0, 5, 10, 10, 5, 0, -10,
            -10, 5, 5, 10, 10, 5, 5, -10,
            -10, 0, 10, 10, 10, 10, 0, -10,
            -10, 10, 10, 10, 10, 10, 10, -10,
            -10, 5, 0, 0, 0, 0, 5, -10,
            -20, -10, -10, -10, -10, -10, -10, -20};
    private static final int[] ROOK_T = {
            0, 0, 0, 0, 0, 0, 0, 0,
            5, 10, 10, 10, 10, 10, 10, 5,
            -5, 0, 0, 0, 0, 0, 0, -5,
            -5, 0, 0, 0, 0, 0, 0, -5,
            -5, 0, 0, 0, 0, 0, 0, -5,
            -5, 0, 0, 0, 0, 0, 0, -5,
            -5, 0, 0, 0, 0, 0, 0, -5,
            0, 0, 0, 5, 5, 0, 0, 0};
    private static final int[] QUEEN_T = {
            -20, -10, -10, -5, -5, -10, -10, -20,
            -10, 0, 0, 0, 0, 0, 0, -10,
            -10, 0, 5, 5, 5, 5, 0, -10,
            -5, 0, 5, 5, 5, 5, 0, -5,
            0, 0, 5, 5, 5, 5, 0, -5,
            -10, 5, 5, 5, 5, 5, 0, -10,
            -10, 0, 5, 0, 0, 0, 0, -10,
            -20, -10, -10, -5, -5, -10, -10, -20};
    private static final int[] KING_MG_T = {
            -30, -40, -40, -50, -50, -40, -40, -30,
            -30, -40, -40, -50, -50, -40, -40, -30,
            -30, -40, -40, -50, -50, -40, -40, -30,
            -30, -40, -40, -50, -50, -40, -40, -30,
            -20, -30, -30, -40, -40, -30, -30, -20,
            -10, -20, -20, -20, -20, -20, -20, -10,
            20, 20, 0, 0, 0, 0, 20, 20,
            20, 30, 10, 0, 0, 10, 30, 20};
    private static final int[] KING_EG_T = {
            -50, -40, -30, -20, -20, -30, -40, -50,
            -30, -20, -10, 0, 0, -10, -20, -30,
            -30, -10, 20, 30, 30, 20, -10, -30,
            -30, -10, 30, 40, 40, 30, -10, -30,
            -30, -10, 30, 40, 40, 30, -10, -30,
            -30, -10, 20, 30, 30, 20, -10, -30,
            -30, -30, 0, 0, 0, 0, -30, -30,
            -50, -30, -30, -30, -30, -30, -30, -50};
    private static final int[][] PST = {null, PAWN_T, KNIGHT_T, BISHOP_T, ROOK_T, QUEEN_T};
    private static final int[] TROPISM = {0, 0, 3, 1, 2, 4, 0};
    private static final int[] PASSED_BONUS = {0, 0, 10, 20, 35, 60, 100, 0};

    private final Board board;
    private final int level;
    private final Random rnd;
    private final boolean aiWhite;
    private final int contempt;
    private final int[][] moveBuf = new int[MAX_PLY][256];
    private final int[][] scoreBuf = new int[MAX_PLY][256];
    private final int[][] killers = new int[MAX_PLY][2];
    private final int[][] history = new int[64][64];
    private long deadline;
    private boolean useTime;
    private boolean timeUp;
    private long nodes;

    private ChessAI(Board board, int level, Random rnd) {
        this.board = board;
        this.level = level;
        this.rnd = rnd;
        this.aiWhite = board.whiteToMove;
        this.contempt = level >= 4 ? 25 : 0;
    }

    /** Returns the best encoded move for the side to move of {@code source}, or 0 if there is no legal move. */
    public static int chooseMove(Board source, int level, Random rnd) {
        int lvl = Math.max(1, Math.min(4, level));
        return new ChessAI(source.copy(), lvl, rnd).think();
    }

    private int think() {
        int[] root = new int[256];
        int[] rootScores = new int[256];
        int n = board.legalMoves(root);
        if (n == 0) {
            return 0;
        }
        if (n == 1) {
            return root[0];
        }
        if (level == 1 && rnd.nextDouble() < 0.30) {
            return root[rnd.nextInt(n)];
        }
        int maxDepth = level == 1 ? 1 : level == 2 ? 2 : level == 3 ? 3 : 5;
        long timeLimitMs = level == 4 ? 4000 : level == 3 ? 2500 : 0;
        int noise = level == 1 ? 60 : level == 2 ? 12 : level == 3 ? 3 : 0;
        deadline = System.nanoTime() + timeLimitMs * 1_000_000L;
        scoreMoves(root, rootScores, n, 0);
        sortAll(root, rootScores, n);
        int bestMove = root[0];
        for (int depth = 1; depth <= maxDepth; depth++) {
            useTime = timeLimitMs > 0 && depth > 1;
            timeUp = false;
            int alpha = -INF;
            int iterBest = 0;
            int iterScore = -INF;
            for (int i = 0; i < n; i++) {
                int m = root[i];
                board.makeMove(m);
                int score;
                if (level <= 2) {
                    score = -search(depth - 1, -INF, INF, 1);
                } else {
                    score = -search(depth - 1, -INF, -alpha, 1);
                }
                board.unmakeMove();
                if (timeUp) {
                    break;
                }
                if (noise > 0) {
                    score += rnd.nextInt(noise * 2 + 1) - noise;
                }
                if (score > iterScore) {
                    iterScore = score;
                    iterBest = m;
                }
                if (level > 2 && score > alpha) {
                    alpha = score;
                }
            }
            if (timeUp) {
                break;
            }
            bestMove = iterBest;
            if (Math.abs(iterScore) >= MATE - 100) {
                break;
            }
            // principal variation first on the next iteration
            int idx = 0;
            for (int i = 0; i < n; i++) {
                if (root[i] == bestMove) {
                    idx = i;
                    break;
                }
            }
            for (int i = idx; i > 0; i--) {
                root[i] = root[i - 1];
            }
            root[0] = bestMove;
        }
        return bestMove;
    }

    private int drawScore() {
        // contempt: the AI (level 4) avoids draws
        return board.whiteToMove == aiWhite ? -contempt : contempt;
    }

    private int search(int depth, int alpha, int beta, int ply) {
        if ((++nodes & 1023) == 0 && useTime && System.nanoTime() > deadline) {
            timeUp = true;
        }
        if (timeUp) {
            return 0;
        }
        boolean white = board.whiteToMove;
        boolean inCheck = board.isInCheck(white);
        if (inCheck && level >= 4 && ply < 12) {
            depth++;
        }
        if (depth <= 0 || ply >= MAX_PLY - 2) {
            return level >= 3 ? quiesce(alpha, beta, ply, 0) : evaluate();
        }
        if (board.halfmoveClock >= 100) {
            return drawScore();
        }
        int[] moves = moveBuf[ply];
        int[] scores = scoreBuf[ply];
        int n = board.generate(moves, false);
        scoreMoves(moves, scores, n, ply);
        int best = -INF;
        int legal = 0;
        for (int i = 0; i < n; i++) {
            int bi = i;
            for (int j = i + 1; j < n; j++) {
                if (scores[j] > scores[bi]) bi = j;
            }
            if (bi != i) {
                int tm = moves[i];
                moves[i] = moves[bi];
                moves[bi] = tm;
                int ts = scores[i];
                scores[i] = scores[bi];
                scores[bi] = ts;
            }
            int m = moves[i];
            boolean quiet = board.squares[Board.to(m)] == 0 && Board.promotion(m) == 0;
            board.makeMove(m);
            if (board.isAttacked(board.kingSquare(white), !white)) {
                board.unmakeMove();
                continue;
            }
            legal++;
            int score = -search(depth - 1, -beta, -alpha, ply + 1);
            board.unmakeMove();
            if (timeUp) {
                return 0;
            }
            if (score > best) {
                best = score;
            }
            if (score > alpha) {
                alpha = score;
            }
            if (alpha >= beta) {
                if (quiet) {
                    if (killers[ply][0] != m) {
                        killers[ply][1] = killers[ply][0];
                        killers[ply][0] = m;
                    }
                    int from = Board.from(m);
                    int to = Board.to(m);
                    history[from][to] = Math.min(400_000, history[from][to] + depth * depth);
                }
                break;
            }
        }
        if (legal == 0) {
            return inCheck ? -MATE + ply : drawScore();
        }
        return best;
    }

    private int quiesce(int alpha, int beta, int ply, int qd) {
        if ((++nodes & 1023) == 0 && useTime && System.nanoTime() > deadline) {
            timeUp = true;
        }
        if (timeUp) {
            return 0;
        }
        int stand = evaluate();
        if (stand >= beta) {
            return beta;
        }
        if (stand > alpha) {
            alpha = stand;
        }
        int limit = level >= 4 ? 8 : 4;
        if (qd >= limit || ply >= MAX_PLY - 2) {
            return alpha;
        }
        boolean white = board.whiteToMove;
        int[] moves = moveBuf[ply];
        int[] scores = scoreBuf[ply];
        int n = board.generate(moves, true);
        scoreMoves(moves, scores, n, ply);
        for (int i = 0; i < n; i++) {
            int bi = i;
            for (int j = i + 1; j < n; j++) {
                if (scores[j] > scores[bi]) bi = j;
            }
            if (bi != i) {
                int tm = moves[i];
                moves[i] = moves[bi];
                moves[bi] = tm;
                int ts = scores[i];
                scores[i] = scores[bi];
                scores[bi] = ts;
            }
            board.makeMove(moves[i]);
            if (board.isAttacked(board.kingSquare(white), !white)) {
                board.unmakeMove();
                continue;
            }
            int score = -quiesce(-beta, -alpha, ply + 1, qd + 1);
            board.unmakeMove();
            if (timeUp) {
                return 0;
            }
            if (score >= beta) {
                return beta;
            }
            if (score > alpha) {
                alpha = score;
            }
        }
        return alpha;
    }

    private void scoreMoves(int[] moves, int[] scores, int n, int ply) {
        int[] sq = board.squares;
        for (int i = 0; i < n; i++) {
            int m = moves[i];
            int from = Board.from(m);
            int to = Board.to(m);
            int promo = Board.promotion(m);
            int attacker = Math.abs(sq[from]);
            int victim = Math.abs(sq[to]);
            if (victim == 0 && attacker == Board.PAWN && (from & 7) != (to & 7)) {
                victim = Board.PAWN;
            }
            int s;
            if (victim != 0) {
                s = 1_000_000 + VALUE[victim] * 16 - attacker;
            } else if (promo != 0) {
                s = 900_000 + promo;
            } else if (m == killers[ply][0]) {
                s = 800_000;
            } else if (m == killers[ply][1]) {
                s = 700_000;
            } else {
                s = history[from][to];
            }
            scores[i] = s;
        }
    }

    private void sortAll(int[] moves, int[] scores, int n) {
        for (int i = 1; i < n; i++) {
            int m = moves[i];
            int s = scores[i];
            int j = i - 1;
            while (j >= 0 && scores[j] < s) {
                moves[j + 1] = moves[j];
                scores[j + 1] = scores[j];
                j--;
            }
            moves[j + 1] = m;
            scores[j + 1] = s;
        }
    }

    /** Static evaluation from the point of view of the side to move. */
    private int evaluate() {
        int[] sq = board.squares;
        int score = 0;
        int nonPawnMaterial = 0;
        int whiteMaterial = 0;
        int blackMaterial = 0;
        int whiteBishops = 0;
        int blackBishops = 0;
        int wk = board.kingSquare(true);
        int bk = board.kingSquare(false);
        for (int s = 0; s < 64; s++) {
            int p = sq[s];
            if (p == 0) continue;
            int type = p > 0 ? p : -p;
            if (type == Board.KING) continue;
            boolean white = p > 0;
            int r = s >> 3;
            int f = s & 7;
            int idx = white ? (7 - r) * 8 + f : r * 8 + f;
            int v = VALUE[type] + PST[type][idx];
            if (level >= 4) {
                if (type == Board.PAWN) {
                    v += passedPawnBonus(sq, white, r, f);
                } else {
                    int ek = white ? bk : wk;
                    int dist = Math.max(Math.abs((ek >> 3) - r), Math.abs((ek & 7) - f));
                    v += (7 - dist) * TROPISM[type];
                }
            }
            if (white) {
                score += v;
                whiteMaterial += VALUE[type];
            } else {
                score -= v;
                blackMaterial += VALUE[type];
            }
            if (type != Board.PAWN) {
                nonPawnMaterial += VALUE[type];
                if (type == Board.BISHOP) {
                    if (white) whiteBishops++;
                    else blackBishops++;
                }
            }
        }
        double endgame = nonPawnMaterial <= 1600 ? 1.0 : nonPawnMaterial >= 3600 ? 0.0 : (3600 - nonPawnMaterial) / 2000.0;
        int wkIdx = (7 - (wk >> 3)) * 8 + (wk & 7);
        int bkIdx = (bk >> 3) * 8 + (bk & 7);
        score += (int) (KING_MG_T[wkIdx] * (1 - endgame) + KING_EG_T[wkIdx] * endgame);
        score -= (int) (KING_MG_T[bkIdx] * (1 - endgame) + KING_EG_T[bkIdx] * endgame);
        if (level >= 3) {
            if (whiteBishops >= 2) score += 30;
            if (blackBishops >= 2) score -= 30;
            score += (int) (pawnShield(sq, true, wk) * (1 - endgame));
            score -= (int) (pawnShield(sq, false, bk) * (1 - endgame));
        }
        if (level >= 4 && endgame > 0.5) {
            int diff = whiteMaterial - blackMaterial;
            if (diff >= 300) {
                score += mopUp(wk, bk);
            } else if (diff <= -300) {
                score -= mopUp(bk, wk);
            }
        }
        return board.whiteToMove ? score : -score;
    }

    private static int pawnShield(int[] sq, boolean white, int kingSq) {
        int r = kingSq >> 3;
        int f = kingSq & 7;
        if (white ? r > 1 : r < 6) {
            return 0;
        }
        int dir = white ? 1 : -1;
        int own = white ? Board.PAWN : -Board.PAWN;
        int bonus = 0;
        for (int df = -1; df <= 1; df++) {
            int nf = f + df;
            if (nf < 0 || nf > 7) continue;
            int r1 = r + dir;
            int r2 = r + 2 * dir;
            if (r1 >= 0 && r1 < 8 && sq[r1 * 8 + nf] == own) {
                bonus += 10;
            } else if (r2 >= 0 && r2 < 8 && sq[r2 * 8 + nf] == own) {
                bonus += 5;
            }
        }
        return bonus;
    }

    private static int passedPawnBonus(int[] sq, boolean white, int r, int f) {
        int enemy = white ? -Board.PAWN : Board.PAWN;
        if (white) {
            for (int rr = r + 1; rr <= 6; rr++) {
                for (int ff = Math.max(0, f - 1); ff <= Math.min(7, f + 1); ff++) {
                    if (sq[rr * 8 + ff] == enemy) return 0;
                }
            }
            return PASSED_BONUS[r];
        }
        for (int rr = r - 1; rr >= 1; rr--) {
            for (int ff = Math.max(0, f - 1); ff <= Math.min(7, f + 1); ff++) {
                if (sq[rr * 8 + ff] == enemy) return 0;
            }
        }
        return PASSED_BONUS[7 - r];
    }

    private static int mopUp(int winnerKing, int loserKing) {
        int lr = loserKing >> 3;
        int lf = loserKing & 7;
        int centerDist = Math.max(3 - Math.min(lr, 7 - lr), 3 - Math.min(lf, 7 - lf));
        int kingDist = Math.abs((winnerKing >> 3) - lr) + Math.abs((winnerKing & 7) - lf);
        return centerDist * 10 + (14 - kingDist) * 4;
    }
}
""")

# ----------------------------------------------------------------------------------------------
# Java: duel logic (server side)
# ----------------------------------------------------------------------------------------------

add(JAVA_ROOT + "/duel/DuelDifficulty.java", r"""
package com.chessduel.duel;

import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.MobCategory;

import java.util.Set;

/** Maps a mob to a chess AI strength level (1 = Novice ... 4 = Grandmaster). */
public final class DuelDifficulty {
    private static final Set<String> LEVEL_4 = Set.of(
            "warden", "wither", "ender_dragon", "elder_guardian");

    private static final Set<String> LEVEL_3 = Set.of(
            "enderman", "witch", "ravager", "piglin_brute", "blaze", "guardian", "evoker", "vindicator",
            "wither_skeleton", "shulker", "hoglin", "zoglin", "pillager", "illusioner", "breeze");

    private static final Set<String> LEVEL_2 = Set.of(
            "zombie", "skeleton", "spider", "creeper", "cave_spider", "husk", "stray", "drowned", "slime",
            "zombie_villager", "silverfish", "phantom", "zombified_piglin", "piglin", "magma_cube");

    private static final Set<String> LEVEL_1 = Set.of(
            "sheep", "cow", "chicken", "pig", "villager", "rabbit", "horse", "donkey", "mooshroom", "cat",
            "wandering_trader", "bat", "squid", "cod", "salmon", "turtle", "llama", "fox", "goat");

    private DuelDifficulty() {
    }

    public static int levelFor(Mob mob) {
        String id = BuiltInRegistries.ENTITY_TYPE.getKey(mob.getType()).getPath();
        if (LEVEL_4.contains(id)) return 4;
        if (LEVEL_3.contains(id)) return 3;
        if (LEVEL_2.contains(id)) return 2;
        if (LEVEL_1.contains(id)) return 1;
        double maxHealth = mob.getMaxHealth();
        if (maxHealth >= 100.0D) return 4;
        if (maxHealth >= 40.0D) return 3;
        MobCategory category = mob.getType().getCategory();
        if (category == MobCategory.MONSTER) {
            return maxHealth >= 30.0D ? 3 : 2;
        }
        if (category.isFriendly()) {
            return 1;
        }
        return 2;
    }
}
""")

add(JAVA_ROOT + "/duel/DuelSession.java", r"""
package com.chessduel.duel;

import com.chessduel.chess.ChessGame;
import net.minecraft.server.level.ServerLevel;

import java.util.HashMap;
import java.util.Map;
import java.util.UUID;

/** State of one running duel (server side only). */
public final class DuelSession {
    public record FrozenState(boolean noAi, boolean noGravity) {
    }

    public final UUID playerId;
    public final UUID mobId;
    public final ServerLevel level;
    public final int difficulty;
    public final String mobName;
    public final long startTick;
    public final ChessGame game = new ChessGame();
    public final Map<UUID, FrozenState> frozen = new HashMap<>();

    public float mobHealth;
    public float mobMaxHealth;
    public boolean coinResolved;
    public boolean playerWhite = true;
    public boolean aiThinking;
    public boolean finished;

    public DuelSession(UUID playerId, UUID mobId, ServerLevel level, int difficulty, String mobName,
                       float mobHealth, float mobMaxHealth) {
        this.playerId = playerId;
        this.mobId = mobId;
        this.level = level;
        this.difficulty = difficulty;
        this.mobName = mobName;
        this.mobHealth = mobHealth;
        this.mobMaxHealth = mobMaxHealth;
        this.startTick = level.getGameTime();
    }
}
""")

add(JAVA_ROOT + "/duel/DuelManager.java", r"""
package com.chessduel.duel;

import com.chessduel.chess.Board;
import com.chessduel.chess.ChessAI;
import com.chessduel.chess.ChessGame;
import com.chessduel.network.CoinResultPacket;
import com.chessduel.network.GameStatePacket;
import com.chessduel.network.ModNetwork;
import com.chessduel.network.OpenDuelPacket;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.boss.enderdragon.EnderDragon;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.server.ServerLifecycleHooks;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.Map;
import java.util.Random;
import java.util.UUID;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/**
 * Server-side duel controller. Everything except the AI search runs on the server thread.
 * The chess AI is calculated on a worker thread and its result is queued back to the server thread.
 */
public final class DuelManager {
    public enum Outcome {
        PLAYER_WIN, PLAYER_LOSS, DRAW, ABORTED
    }

    private static final double FREEZE_RADIUS = 16.0D;
    private static final int COOLDOWN_TICKS = 200;
    private static final int COIN_TIMEOUT_TICKS = 1200;
    private static final long MIN_THINK_MS = 700L;

    private static final Random RANDOM = new Random();
    private static final Map<UUID, DuelSession> BY_PLAYER = new HashMap<>();
    private static final Map<UUID, UUID> FROZEN_MOBS = new HashMap<>();
    private static final Map<UUID, Long> COOLDOWNS = new HashMap<>();
    private static final ExecutorService AI_POOL = Executors.newFixedThreadPool(2, runnable -> {
        Thread thread = new Thread(runnable, "ChessDuel-AI");
        thread.setDaemon(true);
        return thread;
    });
    private static boolean bypass;

    private DuelManager() {
    }

    // ------------------------------------------------------------------ queries used by events

    /** True while the duel code itself is dealing damage (so the interception must let it pass). */
    public static boolean isBypass() {
        return bypass;
    }

    /** True for a mob frozen by a duel and for a player who is currently in a duel. */
    public static boolean isProtected(LivingEntity entity) {
        UUID id = entity.getUUID();
        return FROZEN_MOBS.containsKey(id) || BY_PLAYER.containsKey(id);
    }

    // ------------------------------------------------------------------ start

    public static void tryStart(ServerPlayer player, Mob mob) {
        if (BY_PLAYER.containsKey(player.getUUID()) || FROZEN_MOBS.containsKey(mob.getUUID())) {
            return;
        }
        if (mob.level() != player.level() || !mob.isAlive()) {
            return;
        }
        long now = player.serverLevel().getGameTime();
        Long until = COOLDOWNS.get(mob.getUUID());
        if (until != null) {
            if (now < until) {
                player.displayClientMessage(Component.translatable("chessduel.message.cooldown", mob.getDisplayName()), true);
                return;
            }
            COOLDOWNS.remove(mob.getUUID());
        }
        int difficulty = DuelDifficulty.levelFor(mob);
        DuelSession session = new DuelSession(player.getUUID(), mob.getUUID(), player.serverLevel(), difficulty,
                mob.getDisplayName().getString(), mob.getHealth(), mob.getMaxHealth());
        BY_PLAYER.put(player.getUUID(), session);

        freezeMob(session, mob);
        for (Mob other : session.level.getEntitiesOfClass(Mob.class, player.getBoundingBox().inflate(FREEZE_RADIUS))) {
            freezeMob(session, other);
        }

        String typeKey = BuiltInRegistries.ENTITY_TYPE.getKey(mob.getType()).toString();
        ModNetwork.sendToPlayer(player, new OpenDuelPacket(mob.getId(), session.mobName, typeKey,
                session.mobHealth, session.mobMaxHealth, difficulty));
    }

    private static void freezeMob(DuelSession session, Mob mob) {
        if (FROZEN_MOBS.containsKey(mob.getUUID())) {
            return;
        }
        session.frozen.put(mob.getUUID(), new DuelSession.FrozenState(mob.isNoAi(), mob.isNoGravity()));
        FROZEN_MOBS.put(mob.getUUID(), session.playerId);
        mob.getNavigation().stop();
        mob.setNoAi(true);
        mob.setNoGravity(true);
        mob.setDeltaMovement(Vec3.ZERO);
    }

    private static void unfreezeAll(DuelSession session) {
        for (Map.Entry<UUID, DuelSession.FrozenState> entry : session.frozen.entrySet()) {
            FROZEN_MOBS.remove(entry.getKey());
            Entity entity = session.level.getEntity(entry.getKey());
            if (entity instanceof Mob mob) {
                mob.setNoAi(entry.getValue().noAi());
                mob.setNoGravity(entry.getValue().noGravity());
            }
        }
        session.frozen.clear();
    }

    // ------------------------------------------------------------------ packets from the client

    public static void onCoinChoice(ServerPlayer player, boolean heads) {
        DuelSession session = BY_PLAYER.get(player.getUUID());
        if (session == null || session.finished || session.coinResolved) {
            return;
        }
        boolean flip = RANDOM.nextBoolean();
        session.coinResolved = true;
        session.playerWhite = (flip == heads);
        ModNetwork.sendToPlayer(player, new CoinResultPacket(flip, session.playerWhite));
        if (session.playerWhite) {
            sendState(player, session, 0, "");
        } else {
            startAi(player, session);
        }
    }

    public static void onMove(ServerPlayer player, int from, int to, int promotion) {
        DuelSession session = BY_PLAYER.get(player.getUUID());
        if (session == null || session.finished || !session.coinResolved || session.aiThinking) {
            return;
        }
        if (session.game.status() != ChessGame.Status.ONGOING
                || session.game.board().whiteToMove != session.playerWhite) {
            return;
        }
        if (from < 0 || from > 63 || to < 0 || to > 63 || !session.game.play(from, to, promotion)) {
            sendState(player, session, 0, "");
            return;
        }
        if (session.game.status() == ChessGame.Status.ONGOING) {
            startAi(player, session);
        } else {
            finishFromStatus(player, session);
        }
    }

    public static void onResign(ServerPlayer player) {
        DuelSession session = BY_PLAYER.get(player.getUUID());
        if (session != null && !session.finished) {
            finish(session, player, Outcome.PLAYER_LOSS, "chessduel.reason.resign");
        }
    }

    public static void onPlayerLeave(ServerPlayer player) {
        DuelSession session = BY_PLAYER.get(player.getUUID());
        if (session != null && !session.finished) {
            finish(session, null, Outcome.ABORTED, "chessduel.reason.aborted");
        }
    }

    public static void abortAll() {
        for (DuelSession session : new ArrayList<>(BY_PLAYER.values())) {
            finish(session, null, Outcome.ABORTED, "chessduel.reason.aborted");
        }
        BY_PLAYER.clear();
        FROZEN_MOBS.clear();
        COOLDOWNS.clear();
    }

    // ------------------------------------------------------------------ AI

    private static void startAi(ServerPlayer player, DuelSession session) {
        session.aiThinking = true;
        sendState(player, session, 0, "");
        Board copy = session.game.board().copy();
        int level = session.difficulty;
        MinecraftServer server = session.level.getServer();
        UUID playerId = session.playerId;
        CompletableFuture.supplyAsync(() -> {
            long start = System.currentTimeMillis();
            int move;
            try {
                move = ChessAI.chooseMove(copy, level, new Random());
            } catch (Throwable t) {
                move = 0;
            }
            long left = MIN_THINK_MS - (System.currentTimeMillis() - start);
            if (left > 0) {
                try {
                    Thread.sleep(left);
                } catch (InterruptedException ignored) {
                    Thread.currentThread().interrupt();
                }
            }
            return move;
        }, AI_POOL).thenAccept(move -> server.execute(() -> applyAiMove(server, playerId, session, move)));
    }

    private static void applyAiMove(MinecraftServer server, UUID playerId, DuelSession session, int move) {
        if (session.finished || BY_PLAYER.get(playerId) != session) {
            return;
        }
        session.aiThinking = false;
        ServerPlayer player = server.getPlayerList().getPlayer(playerId);
        if (player == null) {
            finish(session, null, Outcome.ABORTED, "chessduel.reason.aborted");
            return;
        }
        if (move == 0 || !session.game.playMove(move)) {
            int fallback = session.game.anyLegalMove();
            if (fallback == 0 || !session.game.playMove(fallback)) {
                finishFromStatus(player, session);
                return;
            }
        }
        if (session.game.status() == ChessGame.Status.ONGOING) {
            sendState(player, session, 0, "");
        } else {
            finishFromStatus(player, session);
        }
    }

    // ------------------------------------------------------------------ ticking

    public static void tick() {
        MinecraftServer server = ServerLifecycleHooks.getCurrentServer();
        if (server == null) {
            return;
        }
        if (server.getTickCount() % 200 == 0 && !COOLDOWNS.isEmpty()) {
            long now = server.overworld().getGameTime();
            COOLDOWNS.values().removeIf(until -> until < now);
        }
        if (BY_PLAYER.isEmpty()) {
            return;
        }
        for (DuelSession session : new ArrayList<>(BY_PLAYER.values())) {
            if (session.finished) {
                continue;
            }
            ServerPlayer player = server.getPlayerList().getPlayer(session.playerId);
            if (player == null || !player.isAlive() || player.serverLevel() != session.level) {
                finish(session, null, Outcome.ABORTED, "chessduel.reason.aborted");
                continue;
            }
            Entity target = session.level.getEntity(session.mobId);
            if (!(target instanceof Mob) || !target.isAlive()) {
                finish(session, player, Outcome.ABORTED, "chessduel.reason.aborted");
                continue;
            }
            for (UUID id : session.frozen.keySet()) {
                Entity frozen = session.level.getEntity(id);
                if (frozen != null) {
                    frozen.setDeltaMovement(Vec3.ZERO);
                }
            }
            if (!session.coinResolved && session.level.getGameTime() - session.startTick > COIN_TIMEOUT_TICKS) {
                finish(session, player, Outcome.ABORTED, "chessduel.reason.aborted");
            }
        }
    }

    // ------------------------------------------------------------------ results

    private static void finishFromStatus(ServerPlayer player, DuelSession session) {
        switch (session.game.status()) {
            case WHITE_WINS -> finish(session, player,
                    session.playerWhite ? Outcome.PLAYER_WIN : Outcome.PLAYER_LOSS, "chessduel.reason.checkmate");
            case BLACK_WINS -> finish(session, player,
                    session.playerWhite ? Outcome.PLAYER_LOSS : Outcome.PLAYER_WIN, "chessduel.reason.checkmate");
            case STALEMATE -> finish(session, player, Outcome.DRAW, "chessduel.reason.stalemate");
            case INSUFFICIENT_MATERIAL -> finish(session, player, Outcome.DRAW, "chessduel.reason.insufficient");
            case THREEFOLD_REPETITION -> finish(session, player, Outcome.DRAW, "chessduel.reason.repetition");
            case FIFTY_MOVE_RULE -> finish(session, player, Outcome.DRAW, "chessduel.reason.fifty");
            default -> {
            }
        }
    }

    private static void finish(DuelSession session, ServerPlayer player, Outcome outcome, String reason) {
        if (session.finished) {
            return;
        }
        session.finished = true;
        session.aiThinking = false;
        BY_PLAYER.remove(session.playerId);
        unfreezeAll(session);
        int code = switch (outcome) {
            case PLAYER_WIN -> 1;
            case PLAYER_LOSS -> 2;
            case DRAW -> 3;
            case ABORTED -> 4;
        };
        if (player != null) {
            sendState(player, session, code, reason);
        }
        switch (outcome) {
            case PLAYER_WIN -> {
                Entity entity = session.level.getEntity(session.mobId);
                if (player != null && entity instanceof Mob mob && mob.isAlive()) {
                    killMob(player, mob);
                }
            }
            case PLAYER_LOSS -> {
                if (player != null && player.isAlive()) {
                    killPlayer(player);
                }
            }
            case DRAW, ABORTED -> COOLDOWNS.put(session.mobId, session.level.getGameTime() + COOLDOWN_TICKS);
        }
    }

    private static void killMob(ServerPlayer player, Mob mob) {
        bypass = true;
        try {
            mob.setInvulnerable(false);
            DamageSource source = player.damageSources().playerAttack(player);
            if (mob instanceof EnderDragon dragon) {
                dragon.hurt(dragon.getSubEntities()[0], source, Float.MAX_VALUE);
            } else {
                mob.hurt(source, Float.MAX_VALUE);
                if (mob.isAlive()) {
                    mob.kill();
                }
            }
        } finally {
            bypass = false;
        }
    }

    private static void killPlayer(ServerPlayer player) {
        bypass = true;
        try {
            player.kill();
        } finally {
            bypass = false;
        }
    }

    private static void sendState(ServerPlayer player, DuelSession session, int status, String reason) {
        Entity entity = session.level.getEntity(session.mobId);
        if (entity instanceof LivingEntity living) {
            session.mobHealth = living.getHealth();
            session.mobMaxHealth = living.getMaxHealth();
        }
        ModNetwork.sendToPlayer(player, new GameStatePacket(
                session.game.board().toFen(), session.game.lastFrom(), session.game.lastTo(), status, reason,
                session.playerWhite, session.aiThinking, session.mobHealth, session.mobMaxHealth));
    }
}
""")

add(JAVA_ROOT + "/event/ServerEvents.java", r"""
package com.chessduel.event;

import com.chessduel.duel.DuelManager;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.tags.DamageTypeTags;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraftforge.common.util.FakePlayer;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.event.entity.living.LivingAttackEvent;
import net.minecraftforge.event.entity.player.PlayerEvent;
import net.minecraftforge.event.server.ServerStoppingEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;

/** Static event handlers (registered with MinecraftForge.EVENT_BUS.register(ServerEvents.class)). */
public final class ServerEvents {
    private ServerEvents() {
    }

    @SubscribeEvent
    public static void onLivingAttack(LivingAttackEvent event) {
        LivingEntity victim = event.getEntity();
        if (victim.level().isClientSide() || DuelManager.isBypass()) {
            return;
        }
        DamageSource source = event.getSource();

        // Frozen duel mobs and duelling players cannot be hurt from outside (but /kill and the void still work).
        if (DuelManager.isProtected(victim)) {
            if (!source.is(DamageTypeTags.BYPASSES_INVULNERABILITY)) {
                event.setCanceled(true);
            }
            return;
        }

        if (!(victim instanceof Mob mob) || victim.isDeadOrDying()) {
            return;
        }
        if (!(source.getEntity() instanceof ServerPlayer player) || player instanceof FakePlayer || player.isSpectator()) {
            return;
        }
        // Melee or ranged attack of a player on a mob: cancel the damage and start a chess duel.
        event.setCanceled(true);
        DuelManager.tryStart(player, mob);
    }

    @SubscribeEvent
    public static void onServerTick(TickEvent.ServerTickEvent event) {
        if (event.phase == TickEvent.Phase.END) {
            DuelManager.tick();
        }
    }

    @SubscribeEvent
    public static void onPlayerLogout(PlayerEvent.PlayerLoggedOutEvent event) {
        if (event.getEntity() instanceof ServerPlayer player) {
            DuelManager.onPlayerLeave(player);
        }
    }

    @SubscribeEvent
    public static void onServerStopping(ServerStoppingEvent event) {
        DuelManager.abortAll();
    }
}
""")

add(JAVA_ROOT + "/ChessDuelMod.java", r"""
package com.chessduel;

import com.chessduel.event.ServerEvents;
import com.chessduel.network.ModNetwork;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.fml.common.Mod;

@Mod(ChessDuelMod.MOD_ID)
public class ChessDuelMod {
    public static final String MOD_ID = "chessduel";

    public ChessDuelMod() {
        ModNetwork.register();
        MinecraftForge.EVENT_BUS.register(ServerEvents.class);
    }
}
""")

# ----------------------------------------------------------------------------------------------
# Java: networking
# ----------------------------------------------------------------------------------------------

add(JAVA_ROOT + "/network/ModNetwork.java", r"""
package com.chessduel.network;

import com.chessduel.ChessDuelMod;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraftforge.network.ChannelBuilder;
import net.minecraftforge.network.NetworkDirection;
import net.minecraftforge.network.PacketDistributor;
import net.minecraftforge.network.SimpleChannel;

public final class ModNetwork {
    public static final SimpleChannel CHANNEL = ChannelBuilder
            .named(ResourceLocation.fromNamespaceAndPath(ChessDuelMod.MOD_ID, "main"))
            .networkProtocolVersion(1)
            .simpleChannel();

    private ModNetwork() {
    }

    public static void register() {
        CHANNEL.messageBuilder(OpenDuelPacket.class, NetworkDirection.PLAY_TO_CLIENT)
                .encoder(OpenDuelPacket::encode)
                .decoder(OpenDuelPacket::decode)
                .consumerMainThread(OpenDuelPacket::handle)
                .add();
        CHANNEL.messageBuilder(CoinResultPacket.class, NetworkDirection.PLAY_TO_CLIENT)
                .encoder(CoinResultPacket::encode)
                .decoder(CoinResultPacket::decode)
                .consumerMainThread(CoinResultPacket::handle)
                .add();
        CHANNEL.messageBuilder(GameStatePacket.class, NetworkDirection.PLAY_TO_CLIENT)
                .encoder(GameStatePacket::encode)
                .decoder(GameStatePacket::decode)
                .consumerMainThread(GameStatePacket::handle)
                .add();
        CHANNEL.messageBuilder(CoinChoicePacket.class, NetworkDirection.PLAY_TO_SERVER)
                .encoder(CoinChoicePacket::encode)
                .decoder(CoinChoicePacket::decode)
                .consumerMainThread(CoinChoicePacket::handle)
                .add();
        CHANNEL.messageBuilder(MovePacket.class, NetworkDirection.PLAY_TO_SERVER)
                .encoder(MovePacket::encode)
                .decoder(MovePacket::decode)
                .consumerMainThread(MovePacket::handle)
                .add();
        CHANNEL.messageBuilder(ResignPacket.class, NetworkDirection.PLAY_TO_SERVER)
                .encoder(ResignPacket::encode)
                .decoder(ResignPacket::decode)
                .consumerMainThread(ResignPacket::handle)
                .add();
    }

    public static void sendToServer(Object message) {
        CHANNEL.send(message, PacketDistributor.SERVER.noArg());
    }

    public static void sendToPlayer(ServerPlayer player, Object message) {
        CHANNEL.send(message, PacketDistributor.PLAYER.with(player));
    }
}
""")

add(JAVA_ROOT + "/network/OpenDuelPacket.java", r"""
package com.chessduel.network;

import com.chessduel.client.ClientPacketHandler;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraftforge.event.network.CustomPayloadEvent;

/** Server -> client: open the chess duel screen. */
public record OpenDuelPacket(int mobId, String mobName, String mobTypeKey, float health, float maxHealth, int level) {

    public static void encode(OpenDuelPacket packet, FriendlyByteBuf buf) {
        buf.writeVarInt(packet.mobId);
        buf.writeUtf(packet.mobName);
        buf.writeUtf(packet.mobTypeKey);
        buf.writeFloat(packet.health);
        buf.writeFloat(packet.maxHealth);
        buf.writeVarInt(packet.level);
    }

    public static OpenDuelPacket decode(FriendlyByteBuf buf) {
        return new OpenDuelPacket(buf.readVarInt(), buf.readUtf(), buf.readUtf(), buf.readFloat(), buf.readFloat(),
                buf.readVarInt());
    }

    public static void handle(OpenDuelPacket packet, CustomPayloadEvent.Context context) {
        ClientPacketHandler.openDuel(packet);
    }
}
""")

add(JAVA_ROOT + "/network/CoinResultPacket.java", r"""
package com.chessduel.network;

import com.chessduel.client.ClientPacketHandler;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraftforge.event.network.CustomPayloadEvent;

/** Server -> client: result of the coin toss. */
public record CoinResultPacket(boolean heads, boolean playerWhite) {

    public static void encode(CoinResultPacket packet, FriendlyByteBuf buf) {
        buf.writeBoolean(packet.heads);
        buf.writeBoolean(packet.playerWhite);
    }

    public static CoinResultPacket decode(FriendlyByteBuf buf) {
        return new CoinResultPacket(buf.readBoolean(), buf.readBoolean());
    }

    public static void handle(CoinResultPacket packet, CustomPayloadEvent.Context context) {
        ClientPacketHandler.coinResult(packet);
    }
}
""")

add(JAVA_ROOT + "/network/GameStatePacket.java", r"""
package com.chessduel.network;

import com.chessduel.client.ClientPacketHandler;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraftforge.event.network.CustomPayloadEvent;

/**
 * Server -> client: full state of the game.
 * status: 0 = ongoing, 1 = player won, 2 = player lost, 3 = draw, 4 = duel aborted.
 */
public record GameStatePacket(String fen, int lastFrom, int lastTo, int status, String reason, boolean playerWhite,
                              boolean thinking, float mobHealth, float mobMaxHealth) {

    public static void encode(GameStatePacket packet, FriendlyByteBuf buf) {
        buf.writeUtf(packet.fen);
        buf.writeVarInt(packet.lastFrom + 1);
        buf.writeVarInt(packet.lastTo + 1);
        buf.writeVarInt(packet.status);
        buf.writeUtf(packet.reason);
        buf.writeBoolean(packet.playerWhite);
        buf.writeBoolean(packet.thinking);
        buf.writeFloat(packet.mobHealth);
        buf.writeFloat(packet.mobMaxHealth);
    }

    public static GameStatePacket decode(FriendlyByteBuf buf) {
        return new GameStatePacket(buf.readUtf(), buf.readVarInt() - 1, buf.readVarInt() - 1, buf.readVarInt(),
                buf.readUtf(), buf.readBoolean(), buf.readBoolean(), buf.readFloat(), buf.readFloat());
    }

    public static void handle(GameStatePacket packet, CustomPayloadEvent.Context context) {
        ClientPacketHandler.gameState(packet);
    }
}
""")

add(JAVA_ROOT + "/network/CoinChoicePacket.java", r"""
package com.chessduel.network;

import com.chessduel.duel.DuelManager;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.server.level.ServerPlayer;
import net.minecraftforge.event.network.CustomPayloadEvent;

/** Client -> server: the player picked a side of the coin. */
public record CoinChoicePacket(boolean heads) {

    public static void encode(CoinChoicePacket packet, FriendlyByteBuf buf) {
        buf.writeBoolean(packet.heads);
    }

    public static CoinChoicePacket decode(FriendlyByteBuf buf) {
        return new CoinChoicePacket(buf.readBoolean());
    }

    public static void handle(CoinChoicePacket packet, CustomPayloadEvent.Context context) {
        ServerPlayer sender = context.getSender();
        if (sender != null) {
            DuelManager.onCoinChoice(sender, packet.heads);
        }
    }
}
""")

add(JAVA_ROOT + "/network/MovePacket.java", r"""
package com.chessduel.network;

import com.chessduel.duel.DuelManager;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.server.level.ServerPlayer;
import net.minecraftforge.event.network.CustomPayloadEvent;

/** Client -> server: the player moves a piece. promotion = piece type (2..5) or 0. */
public record MovePacket(int from, int to, int promotion) {

    public static void encode(MovePacket packet, FriendlyByteBuf buf) {
        buf.writeVarInt(packet.from);
        buf.writeVarInt(packet.to);
        buf.writeVarInt(packet.promotion);
    }

    public static MovePacket decode(FriendlyByteBuf buf) {
        return new MovePacket(buf.readVarInt(), buf.readVarInt(), buf.readVarInt());
    }

    public static void handle(MovePacket packet, CustomPayloadEvent.Context context) {
        ServerPlayer sender = context.getSender();
        if (sender != null) {
            DuelManager.onMove(sender, packet.from, packet.to, packet.promotion);
        }
    }
}
""")

add(JAVA_ROOT + "/network/ResignPacket.java", r"""
package com.chessduel.network;

import com.chessduel.duel.DuelManager;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.server.level.ServerPlayer;
import net.minecraftforge.event.network.CustomPayloadEvent;

/** Client -> server: the player resigns (counts as a defeat). */
public record ResignPacket() {

    public static void encode(ResignPacket packet, FriendlyByteBuf buf) {
    }

    public static ResignPacket decode(FriendlyByteBuf buf) {
        return new ResignPacket();
    }

    public static void handle(ResignPacket packet, CustomPayloadEvent.Context context) {
        ServerPlayer sender = context.getSender();
        if (sender != null) {
            DuelManager.onResign(sender);
        }
    }
}
""")

# ----------------------------------------------------------------------------------------------
# Java: client
# ----------------------------------------------------------------------------------------------

add(JAVA_ROOT + "/client/ClientPacketHandler.java", r"""
package com.chessduel.client;

import com.chessduel.network.CoinResultPacket;
import com.chessduel.network.GameStatePacket;
import com.chessduel.network.OpenDuelPacket;
import net.minecraft.client.Minecraft;

/** Client-only entry points called from the packet handlers (never loaded on a dedicated server). */
public final class ClientPacketHandler {
    private ClientPacketHandler() {
    }

    public static void openDuel(OpenDuelPacket packet) {
        Minecraft minecraft = Minecraft.getInstance();
        if (minecraft.screen instanceof ChessDuelScreen) {
            return;
        }
        minecraft.setScreen(new ChessDuelScreen(packet));
    }

    public static void coinResult(CoinResultPacket packet) {
        Minecraft minecraft = Minecraft.getInstance();
        if (minecraft.screen instanceof ChessDuelScreen screen) {
            screen.onCoinResult(packet);
        }
    }

    public static void gameState(GameStatePacket packet) {
        Minecraft minecraft = Minecraft.getInstance();
        if (minecraft.screen instanceof ChessDuelScreen screen) {
            screen.onGameState(packet);
        }
    }
}
""")

add(JAVA_ROOT + "/client/ChessDuelScreen.java", r"""
package com.chessduel.client;

import com.chessduel.chess.Board;
import com.chessduel.network.CoinChoicePacket;
import com.chessduel.network.CoinResultPacket;
import com.chessduel.network.GameStatePacket;
import com.chessduel.network.ModNetwork;
import com.chessduel.network.MovePacket;
import com.chessduel.network.OpenDuelPacket;
import com.chessduel.network.ResignPacket;
import com.mojang.blaze3d.systems.RenderSystem;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;

import java.util.Random;

/**
 * The chess duel screen: coin toss (heads or tails) followed by an 8x8 board with highlighting.
 * ESC is blocked while the game is running; the only way out is the "Resign" button.
 */
public class ChessDuelScreen extends Screen {
    private static final String[] PIECE_NAMES = {"", "pawn", "knight", "bishop", "rook", "queen", "king"};
    private static final ResourceLocation[][] TEXTURES = new ResourceLocation[2][7];

    static {
        for (int color = 0; color < 2; color++) {
            for (int type = 1; type <= 6; type++) {
                TEXTURES[color][type] = ResourceLocation.fromNamespaceAndPath("chessduel",
                        "textures/gui/pieces/" + (color == 0 ? "white" : "black") + "_" + PIECE_NAMES[type] + ".png");
            }
        }
    }

    private static final int LIGHT_SQUARE = 0xFFF0D9B5;
    private static final int DARK_SQUARE = 0xFFB58863;
    private static final int[] PROMOTION_CHOICES = {Board.QUEEN, Board.ROOK, Board.BISHOP, Board.KNIGHT};
    private static final long COIN_ANIM_MS = 2400L;
    private static final long COIN_HOLD_MS = 1600L;

    private enum Phase {
        COIN_CHOICE, COIN_WAIT, COIN_ANIM, GAME
    }

    private final String mobName;
    private final int difficulty;
    private float mobHealth;
    private float mobMaxHealth;

    private Phase phase = Phase.COIN_CHOICE;
    private Board board = Board.startPosition();
    private boolean playerWhite = true;
    private boolean thinking;
    private int status;
    private String reasonKey = "";
    private int lastFrom = -1;
    private int lastTo = -1;

    private int selected = -1;
    private final int[] legalMoves = new int[256];
    private int legalCount;
    private int promoFrom = -1;
    private int promoTo = -1;

    private boolean coinHeads;
    private long coinStart;
    private GameStatePacket pendingState;

    private int cell;
    private int boardX;
    private int boardY;
    private int panelX;
    private static final int PANEL_WIDTH = 150;

    public ChessDuelScreen(OpenDuelPacket info) {
        super(Component.translatable("chessduel.title"));
        this.mobName = info.mobName();
        this.difficulty = info.level();
        this.mobHealth = info.health();
        this.mobMaxHealth = info.maxHealth();
    }

    // ------------------------------------------------------------------ screen behaviour

    @Override
    public boolean isPauseScreen() {
        return true;
    }

    @Override
    public boolean shouldCloseOnEsc() {
        return status != 0;
    }

    @Override
    protected void init() {
        computeLayout();
        int cx = this.width / 2;
        if (phase == Phase.COIN_CHOICE) {
            this.addRenderableWidget(Button.builder(Component.translatable("chessduel.coin.heads"), b -> chooseCoin(true))
                    .bounds(cx - 160, this.height / 2 + 40, 100, 20).build());
            this.addRenderableWidget(Button.builder(Component.translatable("chessduel.coin.tails"), b -> chooseCoin(false))
                    .bounds(cx - 50, this.height / 2 + 40, 100, 20).build());
            this.addRenderableWidget(Button.builder(Component.translatable("chessduel.coin.random"),
                            b -> chooseCoin(new Random().nextBoolean()))
                    .bounds(cx + 60, this.height / 2 + 40, 100, 20).build());
            this.addRenderableWidget(Button.builder(Component.translatable("chessduel.button.resign"), b -> resign())
                    .bounds(cx - 50, this.height / 2 + 72, 100, 20).build());
        } else if (phase == Phase.GAME) {
            int by = boardY + cell * 8 - 20;
            if (status == 0) {
                this.addRenderableWidget(Button.builder(Component.translatable("chessduel.button.resign"), b -> resign())
                        .bounds(panelX, by, PANEL_WIDTH, 20).build());
            } else {
                this.addRenderableWidget(Button.builder(Component.translatable("chessduel.button.close"), b -> this.onClose())
                        .bounds(panelX, by, PANEL_WIDTH, 20).build());
            }
        }
    }

    private void computeLayout() {
        int avail = Math.min(this.height - 56, this.width - PANEL_WIDTH - 40);
        cell = Math.max(20, avail / 8);
        int totalWidth = cell * 8 + 14 + PANEL_WIDTH;
        boardX = (this.width - totalWidth) / 2;
        boardY = (this.height - cell * 8) / 2 + 8;
        panelX = boardX + cell * 8 + 14;
    }

    @Override
    public void tick() {
        super.tick();
        if (phase == Phase.COIN_ANIM && System.currentTimeMillis() - coinStart > COIN_ANIM_MS + COIN_HOLD_MS) {
            phase = Phase.GAME;
            if (pendingState != null) {
                applyState(pendingState);
                pendingState = null;
            }
            this.rebuildWidgets();
        }
    }

    // ------------------------------------------------------------------ packets

    public void onCoinResult(CoinResultPacket packet) {
        coinHeads = packet.heads();
        playerWhite = packet.playerWhite();
        coinStart = System.currentTimeMillis();
        phase = Phase.COIN_ANIM;
        this.rebuildWidgets();
    }

    public void onGameState(GameStatePacket packet) {
        if (phase == Phase.COIN_ANIM && packet.status() == 0) {
            pendingState = packet;
            return;
        }
        boolean wasOver = status != 0;
        applyState(packet);
        if (phase != Phase.GAME && status != 0) {
            phase = Phase.GAME;
            this.rebuildWidgets();
        } else if (!wasOver && status != 0) {
            this.rebuildWidgets();
        }
    }

    private void applyState(GameStatePacket packet) {
        board = Board.fromFen(packet.fen());
        lastFrom = packet.lastFrom();
        lastTo = packet.lastTo();
        status = packet.status();
        reasonKey = packet.reason();
        playerWhite = packet.playerWhite();
        thinking = packet.thinking();
        mobHealth = packet.mobHealth();
        mobMaxHealth = packet.mobMaxHealth();
        selected = -1;
        promoFrom = -1;
        promoTo = -1;
        legalCount = 0;
        if (status == 0 && board.whiteToMove == playerWhite && !thinking) {
            legalCount = board.legalMoves(legalMoves);
        }
    }

    // ------------------------------------------------------------------ actions

    private void chooseCoin(boolean heads) {
        if (phase != Phase.COIN_CHOICE) {
            return;
        }
        phase = Phase.COIN_WAIT;
        this.rebuildWidgets();
        ModNetwork.sendToServer(new CoinChoicePacket(heads));
    }

    private void resign() {
        ModNetwork.sendToServer(new ResignPacket());
    }

    private boolean isMyTurn() {
        return phase == Phase.GAME && status == 0 && !thinking && board.whiteToMove == playerWhite;
    }

    private void sendMove(int from, int to, int promotion) {
        ModNetwork.sendToServer(new MovePacket(from, to, promotion));
        for (int i = 0; i < legalCount; i++) {
            int m = legalMoves[i];
            if (Board.from(m) == from && Board.to(m) == to && (Board.promotion(m) == 0 || Board.promotion(m) == promotion)) {
                board.makeMove(m);
                break;
            }
        }
        lastFrom = from;
        lastTo = to;
        thinking = true;
        selected = -1;
        promoFrom = -1;
        promoTo = -1;
        legalCount = 0;
    }

    private int squareAt(double mx, double my) {
        int col = (int) Math.floor((mx - boardX) / cell);
        int row = (int) Math.floor((my - boardY) / cell);
        if (col < 0 || col > 7 || row < 0 || row > 7 || mx < boardX || my < boardY) {
            return -1;
        }
        int file = playerWhite ? col : 7 - col;
        int rank = playerWhite ? 7 - row : row;
        return rank * 8 + file;
    }

    @Override
    public boolean mouseClicked(double mx, double my, int button) {
        if (super.mouseClicked(mx, my, button)) {
            return true;
        }
        if (button != 0 || phase != Phase.GAME || status != 0) {
            return true;
        }
        if (promoFrom >= 0) {
            int px = boardX + cell * 2;
            int py = boardY + cell * 3 + cell / 2;
            if (my >= py && my < py + cell && mx >= px && mx < px + cell * 4) {
                int choice = PROMOTION_CHOICES[(int) ((mx - px) / cell)];
                sendMove(promoFrom, promoTo, choice);
            } else {
                promoFrom = -1;
                promoTo = -1;
            }
            return true;
        }
        if (!isMyTurn()) {
            return true;
        }
        int sq = squareAt(mx, my);
        if (sq < 0) {
            selected = -1;
            return true;
        }
        int piece = board.squares[sq];
        if (piece != 0 && (piece > 0) == playerWhite) {
            selected = (selected == sq) ? -1 : sq;
            return true;
        }
        if (selected >= 0) {
            boolean found = false;
            boolean needsPromotion = false;
            for (int i = 0; i < legalCount; i++) {
                int m = legalMoves[i];
                if (Board.from(m) == selected && Board.to(m) == sq) {
                    found = true;
                    if (Board.promotion(m) != 0) {
                        needsPromotion = true;
                    }
                }
            }
            if (!found) {
                selected = -1;
            } else if (needsPromotion) {
                promoFrom = selected;
                promoTo = sq;
            } else {
                sendMove(selected, sq, 0);
            }
        }
        return true;
    }

    // ------------------------------------------------------------------ rendering

    @Override
    public void render(GuiGraphics g, int mouseX, int mouseY, float partialTick) {
        this.renderBackground(g, mouseX, mouseY, partialTick);
        if (phase == Phase.GAME) {
            renderGame(g);
        } else {
            renderCoin(g);
        }
        super.render(g, mouseX, mouseY, partialTick);
    }

    private void drawScaled(GuiGraphics g, Component text, int cx, int y, float scale, int color) {
        g.pose().pushPose();
        g.pose().translate(cx, y, 0);
        g.pose().scale(scale, scale, 1.0F);
        g.drawCenteredString(this.font, text, 0, 0, color);
        g.pose().popPose();
    }

    private void drawCoin(GuiGraphics g, int cx, int cy, int radius, double scaleY, boolean headsFace) {
        int ry = Math.max(1, (int) (radius * scaleY));
        int rim = 0xFF8A5A00;
        int face = headsFace ? 0xFFF2C94C : 0xFFD9A441;
        for (int dy = -ry; dy <= ry; dy++) {
            double k = (double) dy / ry;
            int hw = (int) (radius * Math.sqrt(Math.max(0.0D, 1.0D - k * k)));
            g.fill(cx - hw, cy + dy, cx + hw, cy + dy + 1, rim);
        }
        int innerR = radius - 4;
        int innerRy = Math.max(0, ry - 3);
        for (int dy = -innerRy; dy <= innerRy; dy++) {
            double k = innerRy == 0 ? 0.0D : (double) dy / innerRy;
            int hw = (int) (innerR * Math.sqrt(Math.max(0.0D, 1.0D - k * k)));
            g.fill(cx - hw, cy + dy, cx + hw, cy + dy + 1, face);
        }
        if (scaleY > 0.3D) {
            Component letter = Component.translatable(headsFace ? "chessduel.coin.heads.short" : "chessduel.coin.tails.short");
            g.pose().pushPose();
            g.pose().translate(cx, cy, 0);
            g.pose().scale(2.4F, (float) (2.4D * scaleY), 1.0F);
            g.drawCenteredString(this.font, letter, 0, -4, 0xFF5A3A00);
            g.pose().popPose();
        }
    }

    private void renderCoin(GuiGraphics g) {
        int cx = this.width / 2;
        int cy = this.height / 2;
        drawScaled(g, Component.translatable("chessduel.title"), cx, cy - 110, 2.0F, 0xFFFFFFFF);
        drawScaled(g, Component.translatable("chessduel.coin.title"), cx, cy - 80, 1.5F, 0xFFFFD75E);
        g.drawCenteredString(this.font, Component.translatable("chessduel.coin.subtitle"), cx, cy - 60, 0xFFC8C8C8);
        g.drawCenteredString(this.font,
                Component.literal(mobName).append(Component.literal("  -  "))
                        .append(Component.translatable("chessduel.level", difficulty, Component.translatable("chessduel.level." + difficulty))),
                cx, cy - 46, 0xFFFFFFFF);

        if (phase == Phase.COIN_CHOICE) {
            drawCoin(g, cx, cy - 4, 26, 1.0D, true);
        } else if (phase == Phase.COIN_WAIT) {
            drawCoin(g, cx, cy - 4, 26, 1.0D, true);
            g.drawCenteredString(this.font, Component.translatable("chessduel.coin.flipping"), cx, cy + 36, 0xFFFFFFFF);
        } else {
            long elapsed = System.currentTimeMillis() - coinStart;
            double p = Math.min(1.0D, (double) elapsed / COIN_ANIM_MS);
            double eased = 1.0D - Math.pow(1.0D - p, 2.0D);
            double angle = eased * Math.PI * 12.0D + (coinHeads ? 0.0D : Math.PI);
            double cos = Math.cos(angle);
            int lift = (int) (Math.sin(Math.PI * p) * 70.0D);
            drawCoin(g, cx, cy - 4 - lift, 26, Math.abs(cos), cos > 0.0D);
            if (p >= 1.0D) {
                g.drawCenteredString(this.font,
                        Component.translatable(coinHeads ? "chessduel.coin.result.heads" : "chessduel.coin.result.tails"),
                        cx, cy + 30, 0xFFFFD75E);
                g.drawCenteredString(this.font,
                        Component.translatable(playerWhite ? "chessduel.coin.you_white" : "chessduel.coin.you_black"),
                        cx, cy + 44, playerWhite ? 0xFFFFFFFF : 0xFFB0B0B0);
            } else {
                g.drawCenteredString(this.font, Component.translatable("chessduel.coin.flipping"), cx, cy + 36, 0xFFFFFFFF);
            }
        }
    }

    private void drawPiece(GuiGraphics g, int piece, int x, int y, int size) {
        int type = Math.abs(piece);
        int color = piece > 0 ? 0 : 1;
        RenderSystem.enableBlend();
        RenderSystem.defaultBlendFunc();
        g.blit(TEXTURES[color][type], x, y, size, size, 0.0F, 0.0F, 64, 64, 64, 64);
    }

    private void renderGame(GuiGraphics g) {
        boolean flipped = !playerWhite;
        int kingSquare = board.isInCheck(board.whiteToMove) ? board.kingSquare(board.whiteToMove) : -1;
        int margin = 3;
        g.fill(boardX - margin, boardY - margin, boardX + cell * 8 + margin, boardY + cell * 8 + margin, 0xFF2B1B0E);

        for (int row = 0; row < 8; row++) {
            for (int col = 0; col < 8; col++) {
                int file = flipped ? 7 - col : col;
                int rank = flipped ? row : 7 - row;
                int sq = rank * 8 + file;
                int x = boardX + col * cell;
                int y = boardY + row * cell;
                boolean light = ((rank + file) & 1) == 1;
                g.fill(x, y, x + cell, y + cell, light ? LIGHT_SQUARE : DARK_SQUARE);
                if (sq == lastFrom || sq == lastTo) {
                    g.fill(x, y, x + cell, y + cell, 0x88F6F669);
                }
                if (sq == selected) {
                    g.fill(x, y, x + cell, y + cell, 0xAA5AC85A);
                }
                if (sq == kingSquare) {
                    g.fill(x, y, x + cell, y + cell, 0xAAE03030);
                }
                int piece = board.squares[sq];
                if (piece != 0) {
                    drawPiece(g, piece, x, y, cell);
                }
                if (col == 0) {
                    g.drawString(this.font, String.valueOf(rank + 1), x + 2, y + 2, light ? 0xFF8B5A2B : 0xFFF0D9B5, false);
                }
                if (row == 7) {
                    g.drawString(this.font, String.valueOf((char) ('a' + file)), x + cell - 7, y + cell - 10,
                            light ? 0xFF8B5A2B : 0xFFF0D9B5, false);
                }
            }
        }

        if (selected >= 0 && isMyTurn()) {
            for (int i = 0; i < legalCount; i++) {
                int m = legalMoves[i];
                if (Board.from(m) != selected) continue;
                int to = Board.to(m);
                int file = to & 7;
                int rank = to >> 3;
                int col = flipped ? 7 - file : file;
                int row = flipped ? rank : 7 - rank;
                int x = boardX + col * cell;
                int y = boardY + row * cell;
                boolean capture = board.squares[to] != 0
                        || (Math.abs(board.squares[selected]) == Board.PAWN && (selected & 7) != file);
                if (capture) {
                    int t = Math.max(2, cell / 12);
                    int color = 0xCCC03030;
                    g.fill(x, y, x + cell, y + t, color);
                    g.fill(x, y + cell - t, x + cell, y + cell, color);
                    g.fill(x, y, x + t, y + cell, color);
                    g.fill(x + cell - t, y, x + cell, y + cell, color);
                } else {
                    int r = Math.max(3, cell / 7);
                    g.fill(x + cell / 2 - r, y + cell / 2 - r, x + cell / 2 + r, y + cell / 2 + r, 0xAA2E7D32);
                }
            }
        }

        renderPanel(g);

        if (promoFrom >= 0) {
            int px = boardX + cell * 2;
            int py = boardY + cell * 3 + cell / 2;
            g.fill(px - 4, py - 16, px + cell * 4 + 4, py + cell + 4, 0xEE202020);
            g.drawCenteredString(this.font, Component.translatable("chessduel.promotion.title"), px + cell * 2, py - 12, 0xFFFFFFFF);
            for (int i = 0; i < 4; i++) {
                g.fill(px + i * cell, py, px + (i + 1) * cell, py + cell, (i & 1) == 0 ? LIGHT_SQUARE : DARK_SQUARE);
                drawPiece(g, playerWhite ? PROMOTION_CHOICES[i] : -PROMOTION_CHOICES[i], px + i * cell, py, cell);
            }
        }

        if (status != 0) {
            int by = boardY + cell * 3;
            g.fill(boardX, by, boardX + cell * 8, by + cell * 2, 0xCC101010);
            int color;
            String key;
            switch (status) {
                case 1 -> {
                    color = 0xFF55FF55;
                    key = "chessduel.end.win";
                }
                case 2 -> {
                    color = 0xFFFF5555;
                    key = "chessduel.end.loss";
                }
                case 3 -> {
                    color = 0xFFFFFF55;
                    key = "chessduel.end.draw";
                }
                default -> {
                    color = 0xFFAAAAAA;
                    key = "chessduel.end.aborted";
                }
            }
            drawScaled(g, Component.translatable(key), boardX + cell * 4, by + cell / 2 - 6, 2.2F, color);
            if (!reasonKey.isEmpty()) {
                g.drawCenteredString(this.font, Component.translatable(reasonKey), boardX + cell * 4, by + cell + cell / 3, 0xFFFFFFFF);
            }
        }
    }

    private void renderPanel(GuiGraphics g) {
        int x = panelX;
        int y = boardY;
        g.drawString(this.font, Component.translatable("chessduel.title"), x, y - 14, 0xFFFFD75E, true);
        g.drawString(this.font, Component.translatable("chessduel.opponent"), x, y, 0xFFAAAAAA, false);
        g.drawString(this.font, Component.literal(mobName), x, y + 12, 0xFFFFFFFF, true);
        g.drawString(this.font, Component.translatable("chessduel.level", difficulty,
                Component.translatable("chessduel.level." + difficulty)), x, y + 24, 0xFFFFAA55, false);

        int barY = y + 40;
        float ratio = mobMaxHealth <= 0.0F ? 0.0F : Math.max(0.0F, Math.min(1.0F, mobHealth / mobMaxHealth));
        g.fill(x, barY, x + PANEL_WIDTH, barY + 8, 0xFF303030);
        g.fill(x + 1, barY + 1, x + 1 + (int) ((PANEL_WIDTH - 2) * ratio), barY + 7, 0xFFC02828);
        g.drawString(this.font, Component.translatable("chessduel.health", String.format("%.1f", mobHealth),
                String.format("%.1f", mobMaxHealth)), x, barY + 11, 0xFFE0E0E0, false);

        g.drawString(this.font, Component.translatable("chessduel.you_play",
                Component.translatable(playerWhite ? "chessduel.side.white" : "chessduel.side.black")), x, y + 70, 0xFFFFFFFF, false);
        g.drawString(this.font, Component.translatable("chessduel.move", board.fullmoveNumber), x, y + 82, 0xFFAAAAAA, false);

        if (status == 0) {
            Component text;
            int color;
            if (thinking) {
                text = Component.translatable("chessduel.status.thinking");
                color = 0xFFFFAA55;
            } else if (board.whiteToMove == playerWhite) {
                text = Component.translatable("chessduel.status.your_turn");
                color = 0xFF55FF55;
            } else {
                text = Component.translatable("chessduel.status.waiting");
                color = 0xFFAAAAAA;
            }
            g.drawString(this.font, text, x, y + 100, color, true);
            if (board.isInCheck(board.whiteToMove)) {
                g.drawString(this.font, Component.translatable("chessduel.status.check"), x, y + 114, 0xFFFF5555, true);
            }
        }
    }
}
""")


# ----------------------------------------------------------------------------------------------
# Chess piece textures (pure Python PNG writer, supersampled rasteriser)
# ----------------------------------------------------------------------------------------------

SS = 4
SIZE = 64
GRID = SIZE * SS


def ellipse(cx, cy, rx, ry, n=32):
    return [(cx + rx * math.cos(2 * math.pi * i / n), cy + ry * math.sin(2 * math.pi * i / n)) for i in range(n)]


def rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


PIECE_SHAPES = {
    "pawn": (
        [ellipse(50, 27, 13, 13), [(42, 38), (58, 38), (56, 50), (65, 72), (35, 72), (44, 50)], rect(27, 72, 73, 85)],
        [],
    ),
    "rook": (
        [rect(27, 14, 38, 30), rect(44.5, 14, 55.5, 30), rect(62, 14, 73, 30), rect(27, 28, 73, 38),
         [(33, 38), (67, 38), (64, 68), (36, 68)], rect(27, 66, 73, 76), rect(22, 76, 78, 87)],
        [],
    ),
    "knight": (
        [[(27, 86), (28, 72), (35, 58), (38, 48), (30, 44), (20, 52), (15, 48), (17, 40), (28, 26), (36, 18),
          (40, 10), (46, 17), (54, 13), (58, 22), (70, 36), (76, 52), (74, 68), (73, 86)]],
        [ellipse(40, 29, 2.8, 2.8, 14), [(21, 45), (25, 42), (26, 45)]],
    ),
    "bishop": (
        [ellipse(50, 40, 13, 21), ellipse(50, 15, 5, 5, 16), rect(37, 60, 63, 67),
         [(41, 67), (59, 67), (65, 76), (35, 76)], rect(26, 76, 74, 86)],
        [[(52, 26), (60, 36), (57, 39), (49, 29)]],
    ),
    "queen": (
        [ellipse(25, 28, 5, 5, 16), ellipse(38, 21, 5, 5, 16), ellipse(50, 16, 5, 5, 16), ellipse(62, 21, 5, 5, 16),
         ellipse(75, 28, 5, 5, 16),
         [(25, 32), (35, 56), (38, 26), (46, 56), (50, 21), (54, 56), (62, 26), (65, 56), (75, 32), (70, 68), (30, 68)],
         rect(26, 66, 74, 76), rect(22, 76, 78, 87)],
        [],
    ),
    "king": (
        [rect(46, 5, 54, 30), rect(39, 12, 61, 20), ellipse(50, 42, 17, 13),
         [(32, 46), (68, 46), (72, 68), (28, 68)], rect(26, 66, 74, 76), rect(22, 76, 78, 87)],
        [],
    ),
}

WHITE_FILL = (250, 245, 228)
WHITE_LINE = (28, 28, 32)
BLACK_FILL = (52, 52, 60)
BLACK_LINE = (228, 228, 232)


def fill_polygon(mask, poly):
    scale = SS
    pts = [(x * scale, y * scale) for x, y in poly]
    count = len(pts)
    ys = [p[1] for p in pts]
    y_start = max(0, int(math.floor(min(ys))))
    y_end = min(GRID - 1, int(math.ceil(max(ys))))
    for y in range(y_start, y_end + 1):
        yc = y + 0.5
        xs = []
        for i in range(count):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % count]
            if (y1 <= yc < y2) or (y2 <= yc < y1):
                xs.append(x1 + (yc - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for k in range(0, len(xs) - 1, 2):
            xa = max(0, int(math.ceil(xs[k] - 0.5)))
            xb = min(GRID - 1, int(math.floor(xs[k + 1] - 0.5)))
            if xb >= xa:
                mask[y][xa:xb + 1] = b"\x01" * (xb - xa + 1)


def dilate(mask, radius):
    horizontal = []
    for row in mask:
        prefix = [0]
        for v in row:
            prefix.append(prefix[-1] + v)
        out = bytearray(GRID)
        for x in range(GRID):
            lo = max(0, x - radius)
            hi = min(GRID, x + radius + 1)
            if prefix[hi] - prefix[lo] > 0:
                out[x] = 1
        horizontal.append(out)
    result = [bytearray(GRID) for _ in range(GRID)]
    for x in range(GRID):
        prefix = [0]
        for y in range(GRID):
            prefix.append(prefix[-1] + horizontal[y][x])
        for y in range(GRID):
            lo = max(0, y - radius)
            hi = min(GRID, y + radius + 1)
            if prefix[hi] - prefix[lo] > 0:
                result[y][x] = 1
    return result


def build_piece_classes(name):
    body, details = PIECE_SHAPES[name]
    mask = [bytearray(GRID) for _ in range(GRID)]
    for poly in body:
        fill_polygon(mask, poly)
    detail_mask = [bytearray(GRID) for _ in range(GRID)]
    for poly in details:
        fill_polygon(detail_mask, poly)
    dilated = dilate(mask, 2 * SS)
    # class 0 = transparent, 1 = fill colour, 2 = outline colour
    classes = [bytearray(GRID) for _ in range(GRID)]
    for y in range(GRID):
        for x in range(GRID):
            if mask[y][x]:
                classes[y][x] = 2 if detail_mask[y][x] else 1
            elif dilated[y][x]:
                classes[y][x] = 2
    return classes


def render_piece(classes, fill_color, line_color):
    rows = []
    for py in range(SIZE):
        row = bytearray()
        for px in range(SIZE):
            fills = 0
            lines = 0
            for sy in range(SS):
                chunk = classes[py * SS + sy][px * SS:(px + 1) * SS]
                fills += chunk.count(1)
                lines += chunk.count(2)
            total = fills + lines
            if total == 0:
                row += bytes((0, 0, 0, 0))
            else:
                r = (fill_color[0] * fills + line_color[0] * lines) // total
                g = (fill_color[1] * fills + line_color[1] * lines) // total
                b = (fill_color[2] * fills + line_color[2] * lines) // total
                a = (255 * total) // (SS * SS)
                row += bytes((r, g, b, a))
        rows.append(bytes(row))
    return rows


def png_bytes(rows):
    def chunk(tag, data):
        body = tag + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)

    raw = b"".join(b"\x00" + row for row in rows)
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", struct.pack(">IIBBBBB", SIZE, SIZE, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 9))
            + chunk(b"IEND", b""))


def generate_textures():
    textures = {}
    for name in PIECE_SHAPES:
        classes = build_piece_classes(name)
        textures["white_" + name + ".png"] = png_bytes(render_piece(classes, WHITE_FILL, WHITE_LINE))
        textures["black_" + name + ".png"] = png_bytes(render_piece(classes, BLACK_FILL, BLACK_LINE))
    return textures


# ----------------------------------------------------------------------------------------------
# Writing the project and the ZIP archive
# ----------------------------------------------------------------------------------------------

def write_file(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    mode = "wb" if isinstance(data, bytes) else "w"
    if isinstance(data, bytes):
        with open(path, mode) as handle:
            handle.write(data)
    else:
        with open(path, mode, encoding="utf-8", newline="\n") as handle:
            handle.write(data)


def main():
    if os.path.exists(PROJECT_DIR):
        shutil.rmtree(PROJECT_DIR)
    if os.path.exists(ZIP_NAME):
        os.remove(ZIP_NAME)

    all_files = {}
    for rel, content in FILES.items():
        all_files[rel] = content
    for name, data in generate_textures().items():
        all_files[ASSETS + "/textures/gui/pieces/" + name] = data

    for rel, data in sorted(all_files.items()):
        write_file(os.path.join(PROJECT_DIR, rel), data)
        print("wrote", rel)

    with zipfile.ZipFile(ZIP_NAME, "w", zipfile.ZIP_DEFLATED) as archive:
        for rel in sorted(all_files):
            archive.write(os.path.join(PROJECT_DIR, rel), rel)

    print("\nProject folder: " + os.path.abspath(PROJECT_DIR))
    print("Archive:        " + os.path.abspath(ZIP_NAME) + " (" + str(len(all_files)) + " files)")


if __name__ == "__main__":
    sys.exit(main())
