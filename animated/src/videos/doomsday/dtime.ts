// Auto-updated by tools/mix/doomsday_build_audio.py when custom MP3s are provided.
export interface CompTiming {
  totalS: number;
  scenes: number[];
}

export const DOOMSDAY_TIMINGS: Record<"long" | "short1" | "short2", CompTiming> = {
  long: {
    totalS: 175.0,
    scenes: [0, 14, 27, 41, 55, 70, 86, 102, 118, 131, 147, 160],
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
