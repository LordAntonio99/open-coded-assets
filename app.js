const RELEASES = 'https://github.com/LordAntonio99/open-coded-assets/releases/latest/download/';
const $ = id => document.getElementById(id);
const number = n => n.toLocaleString('en');
const viewer = $('viewer'), status = $('status');
const models = await fetch('models.json').then(r => r.json());

const items = models.map(m => {
  const item = document.createElement('li'), link = document.createElement('a'), image = new Image();
  const length = document.createElement('span'), name = document.createElement('strong');
  link.href = '#' + m.slug;
  link.style.setProperty('--mm', m.size_mm[0]);
  image.src = `models/${m.slug}.webp`;
  image.alt = '';
  length.textContent = number(m.size_mm[0]) + ' mm';
  name.textContent = m.name;
  link.append(image, length, name);
  item.append(link);
  return item;
});
const furniture = m => m.group === 'furniture';  // too big to share a scale with the knives
$('rack').append(...items.filter((_, i) => !furniture(models[i])));
$('furniture').append(...items.filter((_, i) => furniture(models[i])));

const current = () => models.find(m => '#' + m.slug === location.hash) ?? models[0];

function frame(m) {
  // "auto" leaves room to spin the model in any direction, which makes long guns tiny on a wide stage.
  const tall = furniture(m) || m.size_mm[2] > m.size_mm[0] * .8;
  const zoom = furniture(m) ? 100 : tall ? 82 : Math.max(66, Math.min(112, 112 * viewer.clientHeight / viewer.clientWidth));
  viewer.cameraOrbit = `24deg 78deg ${zoom}%`;
  viewer.cameraTarget = tall ? 'auto auto auto' : `auto ${m.aim_m}m auto`;
  viewer.fieldOfView = 'auto';
}

function show() {
  const m = current();
  document.title = `${m.name}: free 3D model, Open Coded Assets`;
  $('name').textContent = m.name;
  $('kind').textContent = m.kind;
  $('text').textContent = m.text;
  const specs = {
    Triangles: number(m.triangles),
    Size: m.size_mm.map(number).join(' × ') + ' mm',
    Materials: m.materials,
    Textures: `up to ${m.texture / 1024}K`,
    Skeleton: m.bones ? m.bones + ' bones' : 'none',
  };
  $('specs').replaceChildren(...Object.entries(specs).map(([term, value]) => {
    const row = document.createElement('div'), dt = document.createElement('dt'), dd = document.createElement('dd');
    dt.textContent = term;
    dd.textContent = value;
    row.append(dt, dd);
    return row;
  }));
  $('download').href = RELEASES + m.slug + '.zip';
  $('download').textContent = `Download ${m.name} (${m.zip_mb} MB)`;
  for (const link of document.querySelectorAll('.rack a')) {
    link.toggleAttribute('aria-current', link.hash === '#' + m.slug);
  }
  status.textContent = `Loading ${m.name}, ${m.web_mb} MB…`;
  viewer.classList.add('loading');
  viewer.alt = `3D model of the ${m.name}, ${m.kind}`;
  frame(m);
  viewer.src = `models/${m.slug}.glb`;
  viewer.jumpCameraToGoal();
}

$('reset').addEventListener('click', () => frame(current()));
viewer.addEventListener('load', () => {
  status.textContent = 'Drag to turn, scroll or pinch to zoom, tap a part to centre it';
  viewer.classList.remove('loading');
});
viewer.addEventListener('error', () => status.textContent = 'The 3D view could not load. Reload the page, or download the files.');
addEventListener('hashchange', () => {
  show();
  viewer.scrollIntoView({ block: 'nearest' });  // on phones the list sits below the view
});
show();
