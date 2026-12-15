import React from "react";
import { Composition } from "remotion";
import { BridgeShort, BRIDGE_FRAMES } from "./videos/bridge/Bridge";
import { PigeonShort, PIGEON_FRAMES } from "./videos/pigeon/Pigeon";
import { TsunamiShort, TSUNAMI_FRAMES } from "./videos/tsunami/Tsunami";
import { LampShort, LAMP_FRAMES } from "./videos/lamp/Lamp";
import { GermsShort, GERMS_FRAMES } from "./videos/germs/Germs";
import { MonaShort, MONA_FRAMES } from "./videos/mona/Mona";
import { EiffelShort, EIFFEL_FRAMES } from "./videos/eiffel/Eiffel";
import { JuiceShort, JUICE_FRAMES } from "./videos/juice/Juice";
import { TogoShort, TOGO_FRAMES } from "./videos/togo/Togo";
import { MinceShort, MINCE_FRAMES } from "./videos/mince/Mince";
import { VanShort, VAN_FRAMES } from "./videos/van/Van";
import { HachiShort, HACHI_FRAMES } from "./videos/hachi/Hachi";
import { CooperLong, COOPER_FRAMES } from "./videos/cooper/Cooper";
import { DoomsdayLong, DoomsdayShort1, DoomsdayShort2, DOOMSDAY_LONG_FRAMES, DOOMSDAY_SHORT1_FRAMES, DOOMSDAY_SHORT2_FRAMES, DOOMSDAY_FPS } from "./videos/doomsday/Doomsday";
import { TestCube } from "./Test";

export const Root: React.FC = () => (
  <>
    <Composition id="BridgeShort" component={BridgeShort} durationInFrames={BRIDGE_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="PigeonShort" component={PigeonShort} durationInFrames={PIGEON_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="TsunamiShort" component={TsunamiShort} durationInFrames={TSUNAMI_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="LampShort" component={LampShort} durationInFrames={LAMP_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="TogoShort" component={TogoShort} durationInFrames={TOGO_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="MinceShort" component={MinceShort} durationInFrames={MINCE_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="VanShort" component={VanShort} durationInFrames={VAN_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="HachiShort" component={HachiShort} durationInFrames={HACHI_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="JuiceShort" component={JuiceShort} durationInFrames={JUICE_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="EiffelShort" component={EiffelShort} durationInFrames={EIFFEL_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="MonaShort" component={MonaShort} durationInFrames={MONA_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="GermsShort" component={GermsShort} durationInFrames={GERMS_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="CooperLong" component={CooperLong} durationInFrames={COOPER_FRAMES} fps={24} width={1920} height={1080} />
    <Composition id="DoomsdayLong" component={DoomsdayLong} durationInFrames={DOOMSDAY_LONG_FRAMES} fps={DOOMSDAY_FPS} width={1920} height={1080} />
    <Composition id="DoomsdayShort1" component={DoomsdayShort1} durationInFrames={DOOMSDAY_SHORT1_FRAMES} fps={DOOMSDAY_FPS} width={1080} height={1920} />
    <Composition id="DoomsdayShort2" component={DoomsdayShort2} durationInFrames={DOOMSDAY_SHORT2_FRAMES} fps={DOOMSDAY_FPS} width={1080} height={1920} />
    <Composition id="TestCube" component={TestCube} durationInFrames={60} fps={30} width={1080} height={1920} />
  </>
);
