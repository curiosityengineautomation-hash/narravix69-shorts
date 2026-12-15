// Auto-updated by tools/mix/doomsday_build_audio.py when custom MP3s are provided.
export interface CompTiming {
  totalS: number;
  scenes: number[];
}

export const DOOMSDAY_TIMINGS: Record<"long" | "short1" | "short2", CompTiming> = {
  long: {
    totalS: 600.0,
    scenes: [
      0, 25, 50, 75, 100, 125, 150, 175,
      200, 225, 250, 275, 300, 325, 350, 375,
      400, 425, 450, 475, 500, 525, 550, 575
    ],
  },
  short1: {
    totalS: 34.0,
    scenes: [0, 7, 15, 25],
  },
  short2: {
    totalS: 34.0,
    scenes: [0, 8, 17, 25],
  },
};
