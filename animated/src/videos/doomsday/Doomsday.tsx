import React from "react";
import { DoomsdayScene } from "./DoomsdayScene";
import { DOOMSDAY_TIMINGS } from "./dtime";

export const DOOMSDAY_FPS = 24;
export const DOOMSDAY_LONG_FRAMES = Math.ceil(DOOMSDAY_TIMINGS.long.totalS * DOOMSDAY_FPS);
export const DOOMSDAY_SHORT1_FRAMES = Math.ceil(DOOMSDAY_TIMINGS.short1.totalS * DOOMSDAY_FPS);
export const DOOMSDAY_SHORT2_FRAMES = Math.ceil(DOOMSDAY_TIMINGS.short2.totalS * DOOMSDAY_FPS);

export const DoomsdayLong: React.FC = () => <DoomsdayScene variant="long" />;
export const DoomsdayShort1: React.FC = () => <DoomsdayScene variant="short1" />;
export const DoomsdayShort2: React.FC = () => <DoomsdayScene variant="short2" />;
