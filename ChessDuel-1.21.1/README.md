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
