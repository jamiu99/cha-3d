const symbols={
  shuffle:'<path d="M3 6h2.5c4 0 7 12 12 12H21m-3-3 3 3-3 3M3 18h2.5c1.6 0 3-1.6 4.3-3.5M14 9c1.3-1.8 2.2-3 3.5-3H21m-3-3 3 3-3 3"/>',
  face:'<circle cx="12" cy="12" r="9.25"/><path d="M8 14q4 5 8 0M9 9v.65M15 9v.65"/>',
  move:'<path d="M3 13h3l3.85-10 4.3 18L18 11h3"/>',
  pause:'<path stroke-width="3" d="M8 5v14M16 5v14"/>',
  play:'<path fill="currentColor" d="M6 4v16l13-8z"/>',
  camera:'<path d="M3.5 6.8h3.6l1.7-3h6.4l1.7 3h3.6A1.5 1.5 0 0 1 22 8.3v10.2a1.5 1.5 0 0 1-1.5 1.5h-17A1.5 1.5 0 0 1 2 18.5V8.3a1.5 1.5 0 0 1 1.5-1.5Z"/><circle cx="12" cy="13" r="4.1"/>',
  expand:'<path d="M4 10V4h6m4 0h6v6m0 4v6h-6m-4 0H4v-6"/>',
  shrink:'<path d="M10 4v6H4m16 0h-6V4m0 16v-6h6M4 14h6v6"/>',
  reset:'<path d="M3 5v5h5M3 10a9 9 0 1 1 .9 6"/>',
  minus:'<path d="M5 12h14"/>',plus:'<path d="M5 12h14M12 5v14"/>',
  orbit:'<path d="M12 18c-5.8 0-10-2.4-10-5.3C2 9.6 6.3 7 12 7s10 2.6 10 5.7c0 2-2.2 3.8-5.4 4.7M9 15l3 3-3 3"/>',
  zoom:'<circle cx="10.5" cy="10.5" r="7.5"/><path d="m16 16 5 5M10.5 7.5v6m-3-3h6"/>',
  hand:'<path d="M8 12V5a1.7 1.7 0 0 1 3.4 0v5-7a1.7 1.7 0 0 1 3.4 0v7-5a1.7 1.7 0 0 1 3.4 0v6-3a1.7 1.7 0 0 1 3.4 0v7c0 4.6-3.7 7-7.7 7-3 0-5.1-1.4-7-3.9L2.7 12c-1.5-2.2.9-3.9 2.6-2.3L8 12Z"/>'
}
export const icon=name=>`<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${symbols[name]}</svg>`

// Little expression keys use the same short muzzle and asymmetrical features
// as the 3-D character. All ink inherits the selected button's text colour.
const path=(d,color='currentColor',fill='none')=>`<path d="${d}" stroke="${color}" fill="${fill}"/>`
const dot=(x,y,r=2,c='currentColor')=>`<circle cx="${x}" cy="${y}" r="${r}" fill="${c}" stroke="none"/>`
const pair=s=>s+`<g transform="translate(44 0) scale(-1 1)">${s}</g>`
const eye=dot(11,13,2.25), eyes=pair(eye), happy=path('M6 14Q10.5 7 15 14'), shut=path('M6 12q4 5 9 0')
const cheeks=pair(path('M3 19h4','#f69895')), nose=path('M20 16h4l-2 2z','currentColor','currentColor')
const smile=nose+path('M16 19q3 4 6-1 3 5 6 1'), frown=path('M16 23q6-6 12 0')
const laugh=path('M16 18q6 2 12 0-1 8-6 8t-6-8Z','currentColor','#ff8681')
const brows=pair(path('M6 6l9-2')), dew=path('M36 4q-5 8 0 8t0-8','#60b8ee','#60b8ee')
const white=dot(10,12,1,'var(--key-bg)')
const thumbs={
  default:eyes+smile, laugh:pair(happy)+laugh+cheeks, squeeze:pair(path('M7 9l7 4-7 4'))+smile,
  wink:eye+path('M29 13q4-5 9 0')+path('M21 20v2a3 3 0 0 0 6 0v-2','#f47979','#f47979')+smile,
  stars:pair(path('M10 5l2 5 5 .5-4 3.6 1 5-4-2.8-4 2.8 1-5-4-3.6 5-.5Z','#efae1f','#ffc74b'))+laugh,
  bashful:pair(shut)+smile+pair(path('M4 20l1-2m3 2 1-2','#f49b9f')),
  love:pair(path('M10 18C-4 10 7 4 10 9c3-5 14 1 0 9Z','#ff6679','#ff6679'))+smile,
  proud:pair(shut)+nose+path('M16 20q7 5 13-3'),
  sly:pair(path('M5 6l10 3M6 12h9')+dot(12,14))+path('M16 21q7 3 13-2'),
  sleepy:pair(shut)+path('M19 22a3 2.5 0 1 0 6 0 3 2.5 0 1 0-6 0M32 3h5l-5 5h5'),
  surprise:pair(dot(11,13,3.3)+white+path('M7 6q4-4 8 0'))+path('M19 22a3 3 0 1 0 6 0 3 3 0 1 0-6 0'),
  omg:dot(9,12,3)+dot(29,12,3)+path('M5 6q4-4 8 0m12 0q4-4 7 0M15 25q4-13 8 0Z')+dew,
  puzzled:path('M6 6q4-4 9-1M29 8l8 2m-9 4h9M17 23l9-3')+eye+dot(32,15),
  awkward:dot(8,14)+dot(27,14)+path('M4 9l8-3m11 0 8 3M13 21q6 2 11-1')+dew,
  dizzy:pair(path('M10 13c2-3 5 2 1 3-6 2-8-7-1-8 6-1 9 6 5 10'))+dot(22,23,2.7),
  please:pair(dot(11,13,4.6)+dot(9.5,11,1.45,'var(--key-bg)')+dot(7,18,2.3,'#64bff5'))+brows+smile,
  bawl:pair(path('M8 14v9m3-9v10','#65bef4')+path('M5 12q5 5 10 0'))+brows+path('M17 25q5-12 10 0Z','currentColor','#ff8681'),
  angry:pair(path('M5 7l10 4')+dot(11,14))+frown+cheeks, disdain:pair(path('M6 11h9')+dot(10,13))+path('M17 22l11-2'),
  speechless:pair(path('M6 14h9'))+frown+path('M31 3l-1 5m5-4-1 5m5-4-1 5')
}
export const thumbnail=name=>`<svg aria-hidden="true" viewBox="0 0 44 30" fill="none" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round">${thumbs[name]}</svg>`
