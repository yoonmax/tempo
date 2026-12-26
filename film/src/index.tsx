import {Composition, registerRoot} from "remotion";
import {Tempo} from "./Tempo";

export const Root = () => (
  <Composition id="Tempo" component={Tempo} width={1920} height={1080} durationInFrames={1080} fps={24}/>
);
registerRoot(Root);
