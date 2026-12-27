// Presentation labels only. Backend phase IDs, camera metadata and measurements stay unchanged.
const locations = {
  A: 'Simpang APPI 2',
  B: 'Simpang Pingit 1',
  C: 'Simpang Sugeng Jeroni',
};

export const phaseTitle = lane => `Fase ${lane.phase ?? lane.cameraId}`;
export const phaseLocation = lane => locations[lane.phase ?? lane.cameraId] ?? lane.label ?? lane.name;
