// Oyunun sesleri ve kafe müziği. Hepsi kodla üretilir, ses dosyası yoktur.
// Her ses (ctx, out, t) alır: ses bağlamı, çıkış ve başlama anı (saniye).

const midi = (note) => 440 * 2 ** ((note - 69) / 12);

function tone(ctx, out, t, { f, to = f, d, v, type = "sine", attack = 0.002 }) {
  const source = ctx.createOscillator();
  const gain = ctx.createGain();
  source.type = type;
  source.frequency.setValueAtTime(f, t);
  if (to !== f) source.frequency.exponentialRampToValueAtTime(to, t + d);
  gain.gain.setValueAtTime(0.0001, t);
  gain.gain.exponentialRampToValueAtTime(v, t + attack);
  gain.gain.exponentialRampToValueAtTime(0.0001, t + d);
  source.connect(gain).connect(out);
  source.start(t);
  source.stop(t + d + 0.02);
}

function noise(ctx, out, t, { d, v, type, f }) {
  const buffer = ctx.createBuffer(1, Math.ceil(ctx.sampleRate * d), ctx.sampleRate);
  const data = buffer.getChannelData(0);
  for (let i = 0; i < data.length; i += 1) data[i] = Math.random() * 2 - 1;
  const source = ctx.createBufferSource();
  const filter = ctx.createBiquadFilter();
  const gain = ctx.createGain();
  source.buffer = buffer;
  filter.type = type;
  filter.frequency.value = f;
  gain.gain.setValueAtTime(v, t);
  gain.gain.exponentialRampToValueAtTime(0.0001, t + d);
  source.connect(filter).connect(gain).connect(out);
  source.start(t);
}

/** Aynı anda çalan sesler: [frekans katı, ses oranı, süre oranı]. Metalde katlar tam sayı değildir. */
function partials(ctx, out, t, f, d, v, list) {
  for (const [ratio, loudness, length] of list) {
    tone(ctx, out, t, { f: f * ratio, d: d * length, v: v * loudness });
  }
}

const bell = (ctx, out, t, note, d, v) =>
  partials(ctx, out, t, midi(note), d, v, [[1, 1, 1], [2.76, 0.45, 0.55], [5.4, 0.22, 0.3]]);

const wood = (ctx, out, t, note, d, v) =>
  partials(ctx, out, t, midi(note), d, v, [[1, 1, 1], [4, 0.3, 0.25]]);

function deskBell(ctx, out, t, d, v) {
  noise(ctx, out, t, { d: 0.015, v: v * 0.8, type: "bandpass", f: 3500 });
  partials(ctx, out, t, 2090, d, v, [[1, 1, 1], [1.004, 0.6, 1], [2.02, 0.3, 0.6], [2.98, 0.4, 0.45], [5.1, 0.2, 0.25]]);
}

function coin(ctx, out, t, d, v) {
  noise(ctx, out, t, { d: 0.012, v: v * 1.2, type: "highpass", f: 5000 });
  partials(ctx, out, t, 3150, d, v, [[1, 1, 1], [1.013, 0.5, 0.9], [1.74, 0.75, 0.7], [2.51, 0.5, 0.5], [3.38, 0.3, 0.35]]);
}

export const SOUNDS = {
  door(ctx, out, t) {
    bell(ctx, out, t, 88, 1.1, 0.13);
    bell(ctx, out, t + 0.22, 84, 1.4, 0.13);
  },
  oven(ctx, out, t) {
    const buffer = ctx.createBuffer(1, ctx.sampleRate * 1.6, ctx.sampleRate);
    const data = buffer.getChannelData(0);
    for (let i = 0; i < data.length; i += 1) {
      data[i] = (Math.random() - 0.5) * (1 - i / data.length) * (Math.random() < 0.004 ? 0.28 : 0.055);
    }
    const source = ctx.createBufferSource();
    source.buffer = buffer;
    source.connect(out);
    source.start(t);
  },
  ready(ctx, out, t) {
    deskBell(ctx, out, t, 0.9, 0.13);
    deskBell(ctx, out, t + 0.17, 1.8, 0.14);
  },
  drop(ctx, out, t) {
    tone(ctx, out, t, { f: 260, to: 110, d: 0.14, v: 0.34 });
    noise(ctx, out, t, { d: 0.05, v: 0.1, type: "lowpass", f: 1400 });
  },
  hurry(ctx, out, t) {
    [79, 74, 79, 74].forEach((note, i) => wood(ctx, out, t + i * 0.2, note, 0.13, 0.2));
  },
  win(ctx, out, t) {
    [84, 88, 91, 96, 100].forEach((note, i) => bell(ctx, out, t + i * 0.055, note, 0.55, 0.065));
  },
  cash(ctx, out, t) {
    // Masada seken para: her sekme bir öncekinden erken, kısa ve hafif.
    const bounces = [[0, 0.13, 0.34], [0.17, 0.09, 0.26], [0.29, 0.065, 0.2], [0.375, 0.045, 0.16], [0.435, 0.03, 0.13], [0.475, 0.02, 0.1]];
    for (const [at, v, d] of bounces) coin(ctx, out, t + at, d, v);
  },
  oops(ctx, out, t) {
    tone(ctx, out, t, { f: 980, to: 300, d: 0.5, v: 0.16, attack: 0.03 });
    tone(ctx, out, t, { f: 1960, to: 600, d: 0.4, v: 0.02, attack: 0.03 });
  },
  end(ctx, out, t) {
    [84, 83, 79, 76, 79, 84].forEach((note, i) => bell(ctx, out, t + i * 0.22, note, 1, 0.1));
  },
};

// Kafe müziği: 8 ölçü, dört vuruş. Akorların ilk notası bas, ezgi [vuruş, nota] çiftleridir.
const BEAT = 0.58;
const TUNE_SECONDS = 8 * 4 * BEAT;
const CHORDS = [[48, 64, 67, 72], [45, 64, 69, 72], [41, 65, 69, 72], [43, 62, 67, 71]];
const MELODY = [
  [0, 76], [1, 79], [1.5, 76], [2.5, 74], [4, 72], [5, 76], [5.5, 74], [6.5, 69],
  [8, 69], [9, 72], [9.5, 74], [10.5, 72], [12, 74], [13.5, 71], [14.5, 67],
  [16, 76], [17, 79], [17.5, 81], [18.5, 79], [20, 76], [21, 72], [21.5, 74], [22.5, 76],
  [24, 77], [25, 76], [25.5, 74], [26.5, 72], [28, 74], [29, 71], [30, 72],
];

function tune(ctx, out, t) {
  for (let bar = 0; bar < 8; bar += 1) {
    const [bass, ...notes] = CHORDS[bar % 4];
    const at = t + bar * 4 * BEAT;
    tone(ctx, out, at, { f: midi(bass), d: 0.9, v: 0.2, type: "triangle", attack: 0.01 });
    tone(ctx, out, at + 2 * BEAT, { f: midi(bass + 7), d: 0.7, v: 0.14, type: "triangle", attack: 0.01 });
    for (const beat of [1, 1.5, 2.5, 3]) {
      notes.forEach((note, i) =>
        tone(ctx, out, at + beat * BEAT + i * 0.012, { f: midi(note), d: 0.32, v: 0.045, type: "triangle", attack: 0.004 }));
    }
    for (const beat of [1, 3]) noise(ctx, out, at + beat * BEAT, { d: 0.05, v: 0.03, type: "highpass", f: 7000 });
  }
  for (const [beat, note] of MELODY) wood(ctx, out, t + beat * BEAT, note, 0.6, 0.13);
}

/** Müziği hazır döngü olarak verir. İki tur çizilir, ikincisi döner: ilk turun kuyruğu da duyulur, ek belli olmaz. */
export async function cafeTune(ctx) {
  const offline = new OfflineAudioContext(1, Math.ceil(TUNE_SECONDS * 2 * ctx.sampleRate), ctx.sampleRate);
  tune(offline, offline.destination, 0);
  tune(offline, offline.destination, TUNE_SECONDS);
  const source = ctx.createBufferSource();
  source.buffer = await offline.startRendering();
  source.loop = true;
  source.loopStart = TUNE_SECONDS;
  source.loopEnd = TUNE_SECONDS * 2;
  return source;
}
