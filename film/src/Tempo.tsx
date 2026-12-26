import {firstLight} from "./timing";
import {createContext, useContext} from "react";
import {loadFont} from "@remotion/fonts";
import {Audio} from "@remotion/media";
import {
  AbsoluteFill, Easing, Img, Interactive, Sequence, Track, interpolate,
  staticFile, useCurrentFrame, useVideoConfig,
} from "remotion";

void loadFont({
  family: "Cormorant Garamond",
  url: staticFile("cormorant.woff2"),
  weight: "300 700",
});

const ease = {
  extrapolateLeft: "clamp",
  extrapolateRight: "clamp",
  easing: Easing.bezier(0.42, 0, 0.38, 1),
} as const;

const OverlayPass = createContext(false);

// Frames in each shot are continuous in Blender's 60 fps timebase.
// Keep the original in point when moving an editorial sequence.
const Plate = ({start}: {start: number}) => {
  const local = useCurrentFrame();
  const {fps} = useVideoConfig();
  if (useContext(OverlayPass)) return null;
  const number = String(start * fps + local).padStart(4, "0");
  return <Img src={staticFile(`frames/${number}.jpg`)} style={{width: "100%", height: "100%"}}/>;
};

const FirstLight = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const axis = interpolate(frame, [0, 4.5 * fps], [55, 45], ease);
  const slit = interpolate(frame, [firstLight, 1.6 * fps, 4.8 * fps], [0, 3.2, 60], ease);
  const penumbra = interpolate(frame, [firstLight, 2 * fps, 4.7 * fps], [1.8, 10, 25], ease);
  const edge = interpolate(frame, [3 * fps, 4.6 * fps], [1, 0], ease);

  return (
    <>
      <AbsoluteFill style={{
        opacity: edge,
        background: `linear-gradient(163deg,
          black ${axis - slit - penumbra}%,
          transparent ${axis - slit}%,
          transparent ${axis + slit}%,
          black ${axis + slit + penumbra}%)`,
      }}/>
      <AbsoluteFill style={{
        backgroundColor: "black",
        opacity: interpolate(frame, [firstLight, 1.3 * fps, 3.6 * fps], [1, 0.18, 0], ease),
      }}/>
    </>
  );
};

// Let the light fall away just before changes of scale, without overlapping
// unrelated planes of focus or losing time at the mechanical contacts.
const Passage = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  return <AbsoluteFill style={{
    backgroundColor: "black",
    opacity: interpolate(frame,
      [4.6 * fps, 5 * fps, 5.34 * fps, 12.62 * fps, 13 * fps, 13.45 * fps],
      [0, 0.55, 0, 0, 0.7, 0], ease),
  }}/>;
};

const Signature = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  return (
    <AbsoluteFill style={{
      width: "50%", alignItems: "center", justifyContent: "center",
      fontFamily: "Cormorant Garamond", whiteSpace: "nowrap",
    }}>
      <Interactive.Div name="Wordmark" style={{
        fontWeight: 500, fontSize: 116, lineHeight: 1, color: "#f6f1e8",
        paddingLeft: "0.3em", letterSpacing: "0.3em",
        opacity: interpolate(frame, [0.24 * fps, 1.64 * fps], [0, 1], {
          easing: Easing.bezier(0.4, 0, 0.25, 1),
          extrapolateLeft: "clamp", extrapolateRight: "clamp",
        }),
        translate: interpolate(frame, [0.24 * fps, 2 * fps], ["0px 10px", "0px 0px"], {
          easing: Easing.bezier(0.16, 1, 0.3, 1),
          extrapolateLeft: "clamp", extrapolateRight: "clamp",
        }),
      }}>TEMPO</Interactive.Div>
      <Interactive.Div name="Signature" style={{
        fontWeight: 400, fontSize: 46, lineHeight: 1.16, color: "#e5ccb0",
        marginTop: 16, letterSpacing: "0.022em",
        opacity: interpolate(frame, [1.35 * fps, 2.85 * fps], [0, 1], {
          easing: Easing.bezier(0.4, 0, 0.25, 1),
          extrapolateLeft: "clamp", extrapolateRight: "clamp",
        }),
      }}>Time, in its purest form.</Interactive.Div>
    </AbsoluteFill>
  );
};

export const Tempo = ({overlayOnly = false}: {overlayOnly?: boolean}) => {
  const {fps} = useVideoConfig();
  return (
    <OverlayPass.Provider value={overlayOnly}>
    <AbsoluteFill style={{backgroundColor: overlayOnly ? "transparent" : "black"}}>
      <Track name="Plates">
        <Sequence name="The first tick" durationInFrames={5 * fps}>
          <Plate start={0}/>
          <FirstLight/>
        </Sequence>
        <Sequence name="Inside time" from={5 * fps} durationInFrames={8 * fps}>
          <Plate start={5}/>
        </Sequence>
        <Sequence name="The mechanism unfolds" from={13 * fps} durationInFrames={10 * fps}>
          <Plate start={13}/>
        </Sequence>
        <Sequence name="Precision · gear" from={23 * fps} durationInFrames={3 * fps}>
          <Plate start={23}/>
        </Sequence>
        <Sequence name="Precision · screw" from={26 * fps} durationInFrames={2 * fps}>
          <Plate start={26}/>
        </Sequence>
        <Sequence name="Precision · hands" from={28 * fps} durationInFrames={2 * fps}>
          <Plate start={28}/>
        </Sequence>
        <Sequence name="Time assembled" from={30 * fps} durationInFrames={9 * fps}>
          <Plate start={30}/>
        </Sequence>
        <Sequence name="Final reveal" from={39 * fps} durationInFrames={6 * fps}>
          <Plate start={39}/>
        </Sequence>
      </Track>
      <Sequence name="Changes of scale" durationInFrames={14 * fps}>
        <Passage/>
      </Sequence>
      <Sequence name="Signature" from={39 * fps} durationInFrames={6 * fps}>
        <Signature/>
      </Sequence>
      {!overlayOnly && <Audio name="Synchronized mix" src={staticFile("tempo.wav")} from={0} durationInFrames={45 * fps}/>}
    </AbsoluteFill>
    </OverlayPass.Provider>
  );
};
