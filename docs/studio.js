'use strict';

const $ = id => document.getElementById(id);
const photos = {fuji: 'Mt. Fuji', harbor: 'Manarola', tiger: 'Tiger'};
const paintings = {
  night: ['Starry Night', 'Van Gogh'],
  wave: ['The Great Wave', 'Hokusai'],
  abstract: ['Composition VII', 'Kandinsky'],
  sunrise: ['Impression, Sunrise', 'Monet']
};
const paths = {
  controls: 'M3 7h5m4 0h9M3 17h10m4 0h4M8 4h4v6H8zM13 14h4v6h-4z',
  grid: 'M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z',
  stack: 'm12 3 10 5-10 5L2 8zM2 12l10 5 10-5M2 16l10 5 10-5',
  arrow: 'M6 18 18 6M6 6h12v12',
  github: 'M8 21v-3c-4 1-4-2-6-2m14 5v-4a4 4 0 0 0-1-2c4-.5 6-2 6-6 0-1.6-.4-3-1.6-4 0-1 .3-2-.3-3-2 0-3 .8-4 1.5a12 12 0 0 0-6.2 0C7.8 2.8 6.6 2 4.9 2c-.6 1-.3 2-.3 3C3.4 6 3 7.4 3 9c0 4 2 5.5 6 6a4 4 0 0 0-1 2v4',
  shuffle: 'M3 6h2c6 0 7 12 13 12h3m-3-3 3 3-3 3M3 18h2c2 0 3.5-1.3 5-3.1M14 9c1.4-2 2.6-3 4-3h3m-3-3 3 3-3 3',
  download: 'M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5',
  split: 'M12 2v20M9 5H3v14h6M15 5h6v14h-6',
  image: 'M5 3h14q2 0 2 2v14q0 2-2 2H5q-2 0-2-2V5q0-2 2-2ZM3 17l6-6 4 4 3-3 5 5M16 7a1 1 0 1 0 .01 0',
  expand: 'M3 9V3h6m6 0h6v6M3 15v6h6m6 0h6v-6',
  grab: 'm8 8-4 4 4 4m8-8 4 4-4 4',
  play: 'M7 4 20 12 7 20Z', pause: 'M7 5h3v14H7zM15 5h3v14h-3z',
  palette: 'M12 3C7 3 3 7 3 12a9 9 0 0 0 9 9c3 0 1-3 1-4 0-3 8 0 8-6 0-4-4-8-9-8ZM7 12h.3M10 8h.3M15 8h.3M17 11h.3',
  info: 'M12 3a9 9 0 1 1-.01 0ZM12 11v5m0-9v.5',
  pulse: 'M2 12h5l3-8 4 16 3-8h5',
  close: 'M6 6l12 12M6 18 18 6', check: 'm5 12 5 5L20 7'
};
function icon(name) {
  const fill = ['play', 'pause'].includes(name) ? 'currentColor' : 'none';
  return `<svg aria-hidden="true" viewBox="0 0 24 24" fill="${fill}" stroke="currentColor" stroke-width="1.8"
    stroke-linecap="round" stroke-linejoin="round"><path d="${paths[name]}"/></svg>`;
}
document.querySelectorAll('[data-icon]').forEach(el => el.outerHTML = icon(el.dataset.icon));

const steps = GALLERY.steps;
const last = steps.length - 1;
let photo = 'fuji', painting = 'night', weight = 35, index = last;
let mode = 'compare', timer = null, version = 0;

function pairing() {
  return photos[photo] + ' × ' + paintings[painting][0];
}
function framePath(p, a, w, step) {
  return step === 0 ? `media/${p}.jpg` : `renders/${p}-${a}-${w}/${step}.webp`;
}

function selectButtons(container, property, value) {
  for (const button of container.querySelectorAll('button')) {
    button.setAttribute('aria-pressed', button.dataset[property] === String(value));
  }
}

function thumbnails(id, items) {
  for (const [key, item] of Object.entries(items)) {
    const title = Array.isArray(item) ? item[0] : item;
    const author = Array.isArray(item) ? `<small>${item[1]}</small>` : '';
    const button = document.createElement('button');
    button.dataset.key = key;
    button.innerHTML = `<span class="thumb"><img src="media/${key}.jpg" alt=""><span class="tick">${icon('check')}</span></span>
      <span class="caption">${title}${author}</span>`;
    button.onclick = () => {
      if (id === 'photos') photo = key;
      else painting = key;
      chooseRun();
    };
    $(id).append(button);
  }
}
thumbnails('photos', photos);
thumbnails('paintings', paintings);

function setMode(next) {
  mode = next;
  $('canvas').dataset.mode = mode;
  $('compare').disabled = mode !== 'compare' || !index;
  selectButtons(document.querySelector('.modes'), 'mode', mode);
}
document.querySelectorAll('[data-mode]').forEach(b => b.onclick = () => setMode(b.dataset.mode));
$('compare').oninput = () => {
  const percent = $('compare').value;
  $('canvas').style.setProperty('--split', percent + '%');
  $('compare').setAttribute('aria-valuetext', percent + '% original');
  $('canvas').classList.toggle('near-left', percent < 20);
  $('canvas').classList.toggle('near-right', percent > 80);
};
$('compare').oninput();

function plot(rows) {
  const metrics = {content: 'Content loss', style: 'Style loss', loss: 'Total loss'};
  $('graphs').replaceChildren();
  for (const [key, label] of Object.entries(metrics)) {
    const high = Math.max(...rows.map(row => row[key]), 1e-9);
    const chart = document.createElement('div');
    chart.className = 'graph ' + key;
    const points = rows.map((r, i) => [100 * i / last, 90 - 80 * r[key] / high]);
    chart.innerHTML = `<div><span>${label}</span><strong id="${key}Value"></strong></div>
      <div class="spark"><svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">
      <polyline points="${points.map(point => point.join(',')).join(' ')}" fill="none"
        stroke="currentColor" stroke-width="2" vector-effect="non-scaling-stroke"/></svg></div>`;
    rows.forEach((r, i) => {
      const dot = document.createElement('button');
      dot.title = `${label} at step ${r.step} · ${r[key].toFixed(4)}`;
      dot.setAttribute('aria-label', dot.title);
      dot.style.left = points[i][0] + '%';
      dot.style.top = points[i][1] + '%';
      dot.dataset.node = i;
      dot.onclick = () => seek(i);
      chart.lastElementChild.append(dot);
    });
    $('graphs').append(chart);
  }
}

steps.forEach(() => $('dots').append(document.createElement('span')));
$('step').max = last;
$('step').oninput = () => seek(Number($('step').value));
function displayFrame() {
  const row = GALLERY.runs[`${photo}-${painting}-${weight}`][index];
  const path = framePath(photo, painting, weight, row.step);
  const request = ++version;
  $('after').hidden = true;
  $('before').src = `media/${photo}.jpg`;
  $('before').alt = photos[photo] + ' original';
  $('error').hidden = true;
  $('canvas').classList.add('loading');
  $('save').removeAttribute('href');
  $('save').setAttribute('aria-disabled', 'true');
  const next = new Image();
  next.onload = () => {
    if (request !== version) return;
    $('after').src = path;
    $('after').alt = pairing() + ' at step ' + row.step;
    $('after').hidden = false;
    $('canvas').classList.remove('loading');
    $('save').href = path;
    $('save').download = 'prism-' + path.split('/').slice(1).join('-');
    $('save').removeAttribute('aria-disabled');
  };
  next.onerror = () => {
    if (request !== version) return;
    stop();
    $('canvas').classList.remove('loading');
    $('error').hidden = false;
    if ($('error').querySelector('a')) return;
    const link = document.createElement('a');
    link.href = 'preview.jpg';
    link.textContent = 'Open a saved comparison';
    $('error').append(' ', link);
  };
  next.src = path;
  $('step').value = index;
  $('step').setAttribute('aria-valuetext', 'Step ' + row.step + ' of ' + steps[last]);
  $('stepLabel').innerHTML = `<b>${row.step}</b> / ${steps[last]}`;
  $('fill').style.width = 100 * index / last + '%';
  [...$('dots').children].forEach((el, i) => el.className = i === index ? 'current' : i < index ? 'passed' : '');
  $('canvas').classList.toggle('initial', !index);
  $('compare').disabled = mode !== 'compare' || !index;
  $('resultLabel').textContent = index === last ? 'Stylized' : 'Step ' + row.step;
  $('current').textContent = `${pairing()}, weight ${weight}, step ${row.step}`;
  for (const key of ['content','style','loss']) $(key + 'Value').textContent = row[key].toFixed(4);
  document.querySelectorAll('[data-node]').forEach(dot => {
    dot.setAttribute('aria-pressed', Number(dot.dataset.node) === index);
  });
}

function chooseRun() {
  stop();
  selectButtons($('photos'), 'key', photo);
  selectButtons($('paintings'), 'key', painting);
  selectButtons($('weights'), 'weight', weight);
  plot(GALLERY.runs[`${photo}-${painting}-${weight}`]);
  displayFrame();
}
function seek(i) {
  stop();
  index = i;
  displayFrame();
}
function playLabel(label, glyph) {
  $('play').title = label;
  $('play').setAttribute('aria-label', label);
  $('play').innerHTML = icon(glyph);
}
function stop() {
  clearInterval(timer);
  timer = null;
  playLabel('Replay optimization', 'play');
}
$('play').onclick = () => {
  if (timer) return stop();
  if (index === last) {
    index = 0;
    displayFrame();
  }
  playLabel('Pause replay', 'pause');
  timer = setInterval(() => {
    if ($('canvas').classList.contains('loading')) return;
    index++;
    displayFrame();
    if (index === last) stop();
  }, 950);
};
$('shuffle').onclick = () => {
  const choices = Object.keys(GALLERY.runs).filter(k => k !== `${photo}-${painting}-${weight}`);
  const parts = choices[Math.floor(Math.random() * choices.length)].split('-');
  [photo, painting] = parts;
  weight = Number(parts[2]);
  index = last;
  chooseRun();
};
$('zoom').onclick = () => {
  stop();
  $('zoomTitle').textContent = $('current').textContent;
  $('big').append($('canvas'));
  $('lightbox').showModal();
};
$('close').onclick = () => $('lightbox').close();
$('lightbox').onclose = () => $('dock').append($('canvas'));

function gallery() {
  selectButtons($('filter'), 'weight', weight);
  $('tiles').replaceChildren();
  for (const [p, title] of Object.entries(photos)) {
    for (const [a, [style]] of Object.entries(paintings)) {
      const card = document.createElement('a');
      card.href = '#studio';
      card.innerHTML = `<img loading="lazy" src="${framePath(p,a,weight,steps[last])}" alt="">
        <span>${title} × ${style}${icon('arrow')}</span>`;
      card.onclick = () => {
        photo = p;
        painting = a;
        index = last;
        setMode('compare');
        $('compare').value = 38;
        $('compare').oninput();
      };
      $('tiles').append(card);
    }
  }
}
document.querySelectorAll('[data-weight]').forEach(b => b.onclick = () => {
  weight = Number(b.dataset.weight);
  if (b.parentElement.id === 'filter') gallery();
  else chooseRun();
});

function method() {
  $('examples').innerHTML = [
    [`media/${photo}.jpg`, photos[photo]],
    [`media/${painting}.jpg`, paintings[painting].join(' · ')],
    [framePath(photo,painting,weight,steps[last]), 'Step 120 · weight ' + weight]
  ].map(([src, label]) => `<figure><img alt="" src="${src}"><figcaption>${label}</figcaption></figure>`).join('');
}

function route() {
  const id = ['#gallery','#method'].includes(location.hash) ? location.hash.slice(1) : 'studio';
  if ($('lightbox').open) $('lightbox').close();
  stop();
  for (const link of document.querySelectorAll('nav a')) {
    const active = link.hash === '#' + id;
    $(link.hash.slice(1)).hidden = !active;
    if (active) link.setAttribute('aria-current', 'page');
    else link.removeAttribute('aria-current');
  }
  if (id === 'studio') chooseRun();
  if (id === 'gallery') gallery();
  if (id === 'method') method();
  window.scrollTo(0, 0);
}
window.addEventListener('hashchange', route);
document.addEventListener('visibilitychange', () => { if (document.hidden) stop(); });
route();

// Leave the static example visible when startup fails or scripts are blocked.
document.getElementById('startup').remove();
