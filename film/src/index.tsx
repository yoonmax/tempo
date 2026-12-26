import {fps, frameCount} from "./timing";
import {Composition, registerRoot} from "remotion";
import {Tempo} from "./Tempo";

export const Root = () => (
  <Composition id="Tempo" component={Tempo} width={1920} height={1080} durationInFrames={frameCount} fps={fps}/>
);
registerRoot(Root);
