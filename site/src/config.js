// Tunable game data. No rendering code in here, so tests can import it under Node.
export const DIFF = {
  scenic: { id:'scenic', name:'Just the View', tag:'SCENIC', blurb:'No obstacles to fail, no scores to settle. Sit back, wave at elves.', speed:11, warn:6, gap:9, assist:1, lives:Infinity, duckNeed:.6, elfTime:3.6, elfReach:.26, mult:1, crash:'none', combo:0, duckShare:.0, density:0 },
  easy:   { id:'easy', name:'Elf & Safety', tag:'EASY', blurb:'Gentle speed, big warnings, helpful steering and no crashing out.', speed:11.5, warn:5.6, gap:6.6, assist:.62, lives:Infinity, duckNeed:.75, elfTime:3.4, elfReach:.24, mult:1, crash:'bump', combo:0, duckShare:.26, density:1 },
  medium: { id:'medium', name:'Rebel Without a Claus', tag:'MEDIUM', blurb:'Faster, busier, three Christmas lives and checkpoints.', speed:14.5, warn:4.2, gap:4.5, assist:.22, lives:3, duckNeed:1, elfTime:2.5, elfReach:.19, mult:1.25, crash:'life', combo:.15, duckShare:.33, density:1 },
  hard:   { id:'hard', name:'Sleigh What?! Elf Destruct Mode', tag:'HARD', blurb:'Flat out. No help. One proper crash and it’s back to the start.', speed:17.5, warn:3.2, gap:3.3, assist:0, lives:1, duckNeed:1.1, elfTime:1.9, elfReach:.16, mult:1.75, crash:'end', combo:.42, duckShare:.36, density:1 },
};
export const PTS = { elf:100, duck:50, turn:75, present:150, streak:500, section:500, journey:1000 };
export const SECTIONS = [
  { id:'depart', name:'The North Pole Departure', from:0,    to:520,  music:'departure' },
  { id:'forest', name:'The Enchanted Forest',     from:520,  to:1560, music:'forest' },
  { id:'alpine', name:'The Alpine Express',       from:1560, to:2560, music:'alpine' },
  { id:'village',name:'The Great Christmas Village', from:2560, to:3380, music:'village' },
  { id:'frozen', name:'The Frozen Frontier',      from:3380, to:4420, music:'frozen' },
  { id:'finale', name:'The Christmas Grand Finale', from:4420, to:5180, music:'finale' },
];
export const LENGTH = 5180, FINISH = 5120;
export const ROAD = 4.6;            // half width of the trail
export const LANE = 2.75;           // centre of the safe lane beside an obstacle
export const HALF = 0.95;           // half width of the sleigh, for collisions
export const sectionAt = s => { for (let i = SECTIONS.length - 1; i > 0; i--) if (s >= SECTIONS[i].from) return i; return 0; };
export const TROPHY = p => p >= .72 ? 'gold' : p >= .42 ? 'silver' : 'bronze';
export const ACH = {
  driver: ['Certified Elf Driver', 'Finish the whole journey'],
  aint:   ['Sleigh It Ain’t So', 'Hit your first obstacle'],
  branch: ['Branch Manager', 'Duck under 5 branches in one ride'],
  hero:   ['High-Five Festive Hero', '5 high-fives in a row'],
  whisper:['Reindeer Whisperer', '8 correct turns in a row'],
  cause:  ['Claus Without a Cause', 'Finish without stopping for a single present'],
  fav:    ['Santa’s Favourite Designated Driver', 'Finish without a single crash'],
  fast:   ['The Fast and the Festive', 'Finish on Elf Destruct Mode'],
};
export const DEFAULTS = { music:.55, voice:1, sfx:.8, speed:1, duckSens:1, autoSteer:false, thumbSteer:true, vignette:true, reduced:false, subtitles:true, quality:'auto', difficulty:'easy', deviceVoice:false, autoGrab:true };
