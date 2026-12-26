// Prints the character animations and skills of the terminal portfolio as JSON.
// Usage: node --experimental-strip-types frames.mjs <path to kenny-terminal>
import { pathToFileURL } from "node:url";
import { resolve } from "node:path";

const load = file => import(pathToFileURL(resolve(process.argv[2], "app", file)));
const mark = await load("mark.ts");
const { drawModel } = await load("models.ts");
const { skills } = await load("data.ts");

const film = (seconds, fps, draw) =>
  Array.from({ length: Math.round(seconds * fps) }, (_, i) => draw(i / fps));
const lines = text => text.split("\n").slice(0, -1).map(line => line.trimEnd());

// The mark keeps its bleed rows and columns, so falling characters have room.
const size = mark.cols * mark.rows;
const field = { x: new Float32Array(size), y: new Float32Array(size) };
const flash = new Float32Array(size);
const intro = film(mark.opening, 15, time => {
  mark.rain(time, field, flash);
  return [lines(mark.draw(0, 0, 0, field, flash))];
});
const idle = film(mark.loop, 8, time => {
  const { turn, tilt, sweep } = mark.sway(time);
  return [lines(mark.draw(turn, tilt, sweep))];
});
// Start after the models have finished building themselves. The tree makes one full turn.
const model = (name, seconds, fps) => film(seconds, fps, time => drawModel(name, 100 + time).map(lines));

process.stdout.write(JSON.stringify({
  intro, idle, skills,
  tree: model("tree", Math.PI * 2 / 0.22, 5),
}));
