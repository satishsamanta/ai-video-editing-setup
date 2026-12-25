import { allSteps } from "./anim";
import * as fs from "fs";
const s = allSteps();
fs.writeFileSync(process.argv[2], JSON.stringify(s));
console.log(s.length, "steps");
