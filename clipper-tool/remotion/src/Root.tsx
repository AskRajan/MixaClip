import React from "react";
import { Composition, staticFile } from "remotion";
import { GamerClipTemplate } from "./GamerClip";
import { GamerOverlayTemplate } from "./GamerOverlayTemplate";
import rawClipsData from "./clipsData.json";

export const RemotionRoot: React.FC = () => {
  return (
    <>
      {/* 5 Approved Viral Highlights for GTA 6 Gameplay */}
      {rawClipsData.map((clip) => {
        const numStr = String(clip.clip_number).padStart(2, "0");
        const durationFrames = Math.round((clip.duration_seconds || 28.0) * 60);
        const subtitles = (clip.chunks_3s || []).map((chunk) => ({
          text: chunk.text,
          startFrame: Math.round(chunk.start * 60),
          endFrame: Math.round(chunk.end * 60),
        }));

        return (
          <Composition
            key={`Clip-${numStr}`}
            id={`Clip-${numStr}`}
            component={GamerClipTemplate}
            durationInFrames={durationFrames}
            fps={60}
            width={1080}
            height={1920}
            defaultProps={{
              hookText: clip.hook_heading,
              facecamSource: staticFile(`clips/clip_${numStr}_face.mp4`),
              gameplaySource: staticFile(`clips/clip_${numStr}_game.mp4`),
              subtitles,
            }}
          />
        );
      })}

      {/* Demo Compositions */}
      <Composition
        id="GamerClipDemo"
        component={GamerClipTemplate}
        durationInFrames={300}
        fps={60}
        width={1080}
        height={1920}
        defaultProps={{
          hookText: "ONE STARE, AND SHE'S GONE",
        }}
      />

      <Composition
        id="GamerOverlayDemo"
        component={GamerOverlayTemplate}
        durationInFrames={300}
        fps={60}
        width={1080}
        height={1920}
        defaultProps={{
          facecamSource: staticFile("gamer_face.jpg"),
          gameplaySource: staticFile("gameplay.jpg"),
        }}
      />
    </>
  );
};
