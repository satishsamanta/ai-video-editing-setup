import React from "react";
import { Composition } from "remotion";
import { Story } from "./Story";
import { RigTest } from "./RigTest";
import data from "./data.json";
import pick from "./pick.json";

export const RemotionRoot: React.FC = () => (
  <>
    <Composition id="Story" component={Story} durationInFrames={data.duration} fps={data.fps} width={1920} height={1080} />
    <Composition id="Preview" component={Story} defaultProps={{ at: 0.3 }} durationInFrames={data.shots.length} fps={data.fps} width={1920} height={1080} />
    <Composition id="RigTest" component={RigTest} durationInFrames={34} fps={25} width={1920} height={1080} />
    <Composition id="Pick" component={Story} defaultProps={{ pick: pick as number[] }} durationInFrames={(pick as number[]).length} fps={data.fps} width={1920} height={1080} />
  </>
);
