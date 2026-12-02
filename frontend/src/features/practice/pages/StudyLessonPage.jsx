import { useCallback, useEffect, useRef, useState } from "react";
import { Link, useParams } from "react-router-dom";

import xiangFace from "../../../assets/images/xiang/home/xiang_face.webp";
import mouthCuongHong from "../../../assets/images/pronunciation/cuong_hong.jpg";
import mouthLuoiCong from "../../../assets/images/pronunciation/luoi_cong.jpg";
import mouthMatLuoi from "../../../assets/images/pronunciation/mat_luoi.jpg";
import mouthMoi from "../../../assets/images/pronunciation/moi.jpg";
import mouthRang from "../../../assets/images/pronunciation/rang.jpg";
import mouthTronMoi from "../../../assets/images/pronunciation/tron_moi.jpg";
import { useRequest } from "../../../shared/api/useRequest.js";
import Icon from "../../../shared/components/Icon.jsx";
import { mediaUrl } from "../../../shared/utils/format.js";
import { useAuth } from "../../auth/context/AuthContext.jsx";
import { pronounceUrl } from "../../search/api/searchApi.js";
import "../../../shared/styles/catalog.css";
import {
  aiVoiceUrl,
  askStudyAi,
  askStudyByVoice,
  checkSpeakingAudio,
  completeStudyLesson,
  getHskStudyLesson,
  getZeroLesson,
} from "../api/studyApi.js";
import "../styles/study.css";

const AI_VOICE_KEY = "xianglingo-study-ai-voice";
const AI_RATE_KEY = "xianglingo-study-ai-rate";
const AI_RATE_OPTIONS = [
  { value: 0.85, label: "Chậm 0.85x" },
  { value: 1, label: "Chuẩn 1x" },
  { value: 1.15, label: "Nhanh 1.15x" },
];

function readVoicePref() {
  try {
    const raw = localStorage.getItem(AI_VOICE_KEY);
    return raw === null ? true : raw === "1";
  } catch {
    return true;
  }
}

function readRatePref() {
  try {
    const num = Number(localStorage.getItem(AI_RATE_KEY));
    return AI_RATE_OPTIONS.some((o) => o.value === num) ? num : 1;
  } catch {
    return 1;
  }
}

function cleanSpeechText(text) {
  return (text || "")
    .replace(/\*\*(.+?)\*\*/g, "$1")
    .replace(/^#+\s*/gm, "")
    .replace(/[•\-–—]/g, " ")
    .replace(/\s+/g, " ")
    .trim()
    .slice(0, 420);
}

// Chuyển tệp ghi âm trình duyệt (webm/ogg/m4a) sang chuẩn PCM WAV 16kHz mono để Gemini Audio đọc chuẩn 100%
async function encodeAudioBlobToWav(rawBlob, baseName = "record") {
  const fallbackExt = (rawBlob?.type || "").includes("ogg")
    ? "ogg"
    : (rawBlob?.type || "").includes("mp4")
      ? "m4a"
      : "webm";
  try {
    const AudioCtx = typeof window !== "undefined" && (window.AudioContext || window.webkitAudioContext);
    if (!AudioCtx) return { blob: rawBlob, filename: `${baseName}.${fallbackExt}`, rms: 0.05, durationMs: 0 };

    const ctx = new AudioCtx();
    try {
      const arrayBuf = await rawBlob.arrayBuffer();
      const decoded = await ctx.decodeAudioData(arrayBuf);
      const targetRate = 16000;
      const outLen = Math.max(1, Math.round(decoded.duration * targetRate));

      // Trộn đa kênh về 1 kênh mono rồi nội suy về 16kHz
      const numChannels = decoded.numberOfChannels || 1;
      const inLen = decoded.length;
      const mono = new Float32Array(inLen);
      for (let ch = 0; ch < numChannels; ch += 1) {
        const chData = decoded.getChannelData(ch);
        for (let i = 0; i < inLen; i += 1) {
          mono[i] += chData[i] / numChannels;
        }
      }

      const samples = new Int16Array(outLen);
      const ratio = inLen / outLen;
      let sumSq = 0;
      for (let i = 0; i < outLen; i += 1) {
        const srcPos = i * ratio;
        const i0 = Math.floor(srcPos);
        const i1 = Math.min(inLen - 1, i0 + 1);
        const frac = srcPos - i0;
        const sample = mono[i0] * (1 - frac) + mono[i1] * frac;
        const clamped = Math.max(-1, Math.min(1, sample));
        sumSq += clamped * clamped;
        samples[i] = clamped < 0 ? clamped * 0x8000 : clamped * 0x7fff;
      }
      const rms = Math.sqrt(sumSq / outLen);

      const byteLength = 44 + samples.length * 2;
      const wavBuf = new ArrayBuffer(byteLength);
      const view = new DataView(wavBuf);
      const writeStr = (offset, str) => {
        for (let i = 0; i < str.length; i += 1) view.setUint8(offset + i, str.charCodeAt(i));
      };
      writeStr(0, "RIFF");
      view.setUint32(4, 36 + samples.length * 2, true);
      writeStr(8, "WAVE");
      writeStr(12, "fmt ");
      view.setUint32(16, 16, true);
      view.setUint16(20, 1, true); // PCM
      view.setUint16(22, 1, true); // Mono
      view.setUint32(24, targetRate, true);
      view.setUint32(28, targetRate * 2, true);
      view.setUint16(32, 2, true);
      view.setUint16(34, 16, true);
      writeStr(36, "data");
      view.setUint32(40, samples.length * 2, true);
      new Int16Array(wavBuf, 44).set(samples);

      return {
        blob: new Blob([wavBuf], { type: "audio/wav" }),
        filename: `${baseName}.wav`,
        rms,
        durationMs: Math.round(decoded.duration * 1000),
      };
    } finally {
      ctx.close().catch(() => {});
    }
  } catch {
    return { blob: rawBlob, filename: `${baseName}.${fallbackExt}`, rms: 0.05, durationMs: 0 };
  }
}

/* ============================================================================
 * BỘ PHÁT ÂM THANH ĐƠN LUỒNG — CHỐNG CHỒNG TIẾNG TUYỆT ĐỐI
 * Mỗi lần phát mới tăng `speechGen`, hủy mọi fetch/audio/timer cũ trước đó.
 * ============================================================================ */
let speechGen = 0;
let sharedAudio = null;
let currentAudio = null;
let currentAudioKind = "ai"; // "ai" | "zh"
let currentAbort = null;
let currentBlobUrl = null;
let pendingTimer = null;
const prefetchedAudioUrls = new Set();
const SILENT_WAV_DATA_URL = "data:audio/wav;base64,UklGRigAAABXQVZFZm10IBIAAAABAAEARKwAAIhYAQACABAAAABkYXRhAgAAAAEA";

function ensureSharedAudio() {
  if (!sharedAudio && typeof Audio !== "undefined") {
    sharedAudio = new Audio();
  }
  return sharedAudio;
}

// Mở khóa quyền tự phát trên phần tử Audio dùng chung ngay trong thao tác bấm nút (tránh bị trình duyệt chặn sau khi chờ AI 2–5 giây)
function unlockAudioPlayback() {
  const audio = ensureSharedAudio();
  if (!audio || currentAudio) return;
  try {
    audio.muted = true;
    audio.src = SILENT_WAV_DATA_URL;
    const p = audio.play();
    if (p && typeof p.then === "function") {
      p.then(() => {
        if (!currentAudio) {
          audio.pause();
          audio.muted = false;
        }
      }).catch(() => {
        audio.muted = false;
      });
    } else {
      audio.muted = false;
    }
  } catch {
    audio.muted = false;
  }
}

function applyRateToElement(audioEl, rate) {
  if (!audioEl) return;
  const safeRate = Number.isFinite(rate) ? rate : 1;
  if ("preservesPitch" in audioEl) audioEl.preservesPitch = true;
  else if ("webkitPreservesPitch" in audioEl) audioEl.webkitPreservesPitch = true;
  audioEl.playbackRate = safeRate;
}

function applyLivePlaybackRate(rate) {
  if (!currentAudio) return;
  const target = currentAudioKind === "zh" ? Math.min(1, rate) : rate;
  applyRateToElement(currentAudio, target);
}

function prefetchAudioUrl(url, token = null) {
  if (!url || prefetchedAudioUrls.has(url)) return;
  if (prefetchedAudioUrls.size > 60) prefetchedAudioUrls.clear();
  prefetchedAudioUrls.add(url);
  const headers = token ? { Authorization: `Bearer ${token}` } : undefined;
  fetch(url, { cache: "force-cache", headers }).catch(() => {
    prefetchedAudioUrls.delete(url);
  });
}

function prefetchAiText(text, token = null) {
  const cleaned = cleanSpeechText(text);
  if (cleaned) prefetchAudioUrl(aiVoiceUrl(cleaned), token);
}

function stopAllAudio() {
  speechGen += 1;
  if (pendingTimer) {
    clearTimeout(pendingTimer);
    pendingTimer = null;
  }
  if (currentAbort) {
    currentAbort.abort();
    currentAbort = null;
  }
  if (currentAudio) {
    currentAudio.onended = null;
    currentAudio.onerror = null;
    currentAudio.pause();
    currentAudio.src = "";
    currentAudio = null;
  }
  if (currentBlobUrl) {
    URL.revokeObjectURL(currentBlobUrl);
    currentBlobUrl = null;
  }
  if (typeof window !== "undefined" && "speechSynthesis" in window) {
    try {
      window.speechSynthesis.cancel();
    } catch {
      /* trình duyệt không hỗ trợ */
    }
  }
}

function scheduleAfter(ms, fn) {
  const myGen = speechGen;
  if (pendingTimer) clearTimeout(pendingTimer);
  pendingTimer = setTimeout(() => {
    pendingTimer = null;
    if (myGen === speechGen) fn?.();
  }, ms);
}

async function playSerializedMp3(url, fallbackText, fallbackLang, onDone, playbackRate = 1, token = null, onStart = null) {
  stopAllAudio();
  const myGen = speechGen;
  const controller = new AbortController();
  currentAbort = controller;
  const kind = fallbackLang === "zh-CN" ? "zh" : "ai";
  const safeRate = Number.isFinite(playbackRate) ? playbackRate : 1;

  const speakBrowserFallback = () => {
    if (myGen !== speechGen) return;
    let settled = false;
    let started = false;
    const finish = () => {
      if (settled || myGen !== speechGen) return;
      settled = true;
      onDone?.();
    };
    if (fallbackText && typeof window !== "undefined" && "speechSynthesis" in window) {
      try {
        const u = new SpeechSynthesisUtterance(fallbackText);
        u.lang = fallbackLang;
        const baseRate = fallbackLang === "zh-CN" ? 0.9 : 1.04;
        u.rate = Math.max(0.6, Math.min(1.35, baseRate * safeRate));
        if (fallbackLang !== "zh-CN") u.pitch = 1.05;
        u.onstart = () => {
          if (myGen !== speechGen || settled) return;
          started = true;
          onStart?.();
          scheduleAfter(Math.round((4500 + fallbackText.length * 150) / Math.max(0.7, safeRate)), finish);
        };
        u.onend = finish;
        u.onerror = finish;
        // Nếu trình duyệt không có giọng đọc phù hợp / bị chặn (không bật onstart sau 1.5s) -> kết thúc ngay, không treo nút Dừng nói
        scheduleAfter(1500, () => {
          if (!started) {
            try {
              window.speechSynthesis.cancel();
            } catch {
              /* ignore */
            }
            finish();
          }
        });
        window.speechSynthesis.speak(u);
        return;
      } catch {
        /* fallback thất bại -> vẫn gọi onDone */
      }
    }
    finish();
  };

  try {
    const headers = token ? { Authorization: `Bearer ${token}` } : undefined;
    const res = await fetch(url, { signal: controller.signal, cache: "force-cache", headers });
    if (myGen !== speechGen) return;
    if (!res.ok) throw new Error("audio-http");
    const blob = await res.blob();
    if (myGen !== speechGen) return;
    const blobUrl = URL.createObjectURL(blob);
    currentBlobUrl = blobUrl;
    const audio = ensureSharedAudio() || new Audio();
    audio.onended = null;
    audio.onerror = null;
    audio.pause();
    audio.muted = false;
    audio.src = blobUrl;
    audio.currentTime = 0;
    currentAudio = audio;
    currentAudioKind = kind;
    applyRateToElement(audio, safeRate);
    audio.onended = () => {
      if (myGen !== speechGen) return;
      if (currentBlobUrl === blobUrl) {
        URL.revokeObjectURL(blobUrl);
        currentBlobUrl = null;
      }
      if (currentAudio === audio) currentAudio = null;
      onDone?.();
    };
    audio.onerror = () => {
      if (myGen !== speechGen) return;
      if (currentAudio === audio) currentAudio = null;
      speakBrowserFallback();
    };
    await audio.play();
    if (myGen !== speechGen) return;
    onStart?.();
  } catch (err) {
    if (myGen !== speechGen || err?.name === "AbortError") return;
    if (currentAudio) {
      currentAudio.onended = null;
      currentAudio.onerror = null;
      currentAudio = null;
    }
    // Nếu bị trình duyệt chặn tự phát (NotAllowedError) -> tắt trạng thái đang nói gọn gàng để người dùng bấm Nghe lại, không rơi vào speechSynthesis câm
    if (err?.name === "NotAllowedError") {
      onDone?.();
      return;
    }
    speakBrowserFallback();
  }
}

function playChineseAudio(zhText, audioPath = null, onDone = null, userRate = 1) {
  if (!zhText && !audioPath) {
    onDone?.();
    return;
  }
  const url = audioPath ? mediaUrl(audioPath) : pronounceUrl(zhText);
  // Chỉ giảm tốc khi người dùng chọn chậm (0.85x), không tua nhanh phát âm mẫu tiếng Trung để giữ đúng thanh điệu
  playSerializedMp3(url, zhText, "zh-CN", onDone, Math.min(1, userRate));
}

function playAiVoice(text, enabled, onDone = null, userRate = 1, token = null, onStart = null) {
  const cleaned = cleanSpeechText(text);
  if (!enabled || !cleaned) {
    if (onDone) scheduleAfter(600, onDone);
    return;
  }
  playSerializedMp3(aiVoiceUrl(cleaned), cleaned, "vi-VN", onDone, userRate, token, onStart);
}

const STEP_LABELS = ["1. Nghe", "2. Đọc câu", "3. Cách viết", "4. Nói"];

const PRAISE_POOL = [
  (w, idx, total) =>
    total >= 2 && idx === total - 1
      ? `Tuyệt vời! Phá đảo từ cuối ${w.chu_han} luôn rồi!! Hốt trọn ổ bài này luôn bạn tui ơi!`
      : `Tuyệt vời! Ăn gọn chữ ${w.chu_han} trong một nốt nhạc! Não bữa nay chạy mượt như mới nâng cấp RAM á!`,
  (w) => `Tuyệt vời! Chữ ${w.chu_han} giờ nằm gọn trong đầu bạn rồi khỏi chạy đâu thoát!`,
  (w, idx) => `Quá tuyệt vời! Combo ${idx + 1} từ thông não liên tiếp rồi đó! Trình này mấy bữa coi phim không cần phụ đề luôn!`,
  (w) => `Tuyệt vời! Trúng phóc không trượt phát nào, nhớ chữ ${w.chu_han} nghĩa là ${w.nghia} như in luôn ha!`,
  () => "Tuyệt vời! Xịn xò quá chừng, càng học càng sung chứ không hề biết mệt luôn á!",
  (w) => `Tuyệt vời! Chữ ${w.chu_han} bị bạn thu phục hoàn toàn rồi! Tiếp tục săn từ kế bên cho nóng!`,
  () => "Quá tuyệt vời! Chốt đơn ngọt lịm, nghe được hiểu được nhìn phát nhận ra mặt chữ liền luôn!",
  (w) => `Tuyệt vời! Cảm giác làm chủ chữ ${w.chu_han} nó đã gì đâu á, sang từ sau liền!`,
];

const STEP_POOLS = {
  1: [
    (w) => `Từ mới toanh nè: ${w.chu_han}, nghĩa là ${w.nghia}. Nghe thử coi âm thanh nó ra sao nhé!`,
    (w) => `Đón chào thành viên mới: chữ ${w.chu_han}, mang nghĩa ${w.nghia}. Bấm nghe liền tay cho nóng!`,
    (w) => `Chạy mượt phết rồi đó! Giờ làm quen với ${w.chu_han}, nghĩa là ${w.nghia} nha!`,
    (w) => `Mở khóa thêm chữ ${w.chu_han} (${w.nghia}) nè! Lắng nghe coi nó đọc giống tiếng Việt chữ gì hông!`,
    (w) => `Đổi gió sang chữ ${w.chu_han}, nghĩa là ${w.nghia} nhé! Bấm nghe giọng chuẩn trước nè!`,
    (w) => `Càng về sau càng hay nè! Chữ này là ${w.chu_han}, nghĩa là ${w.nghia}. Nghe thử nha!`,
  ],
  2: [
    (w) => `Nghe êm tai rồi ha! Giờ coi người ta quăng ${w.chu_han} vô câu nói chuyện thật sao cho ngầu nè!`,
    (w) => `Đứng một mình hơi cô đơn, cho ${w.chu_han} vô câu ví dụ giao tiếp coi nó biến hóa cỡ nào nha!`,
    (w) => `Tách từng chữ từng nghĩa rồi ráp thành câu có ${w.chu_han} thử xem, dễ hiểu bất ngờ luôn!`,
    (w) => `Áp dụng thực chiến luôn nè! Nghe coi dân bản xứ nói cả câu với ${w.chu_han} sao nhé!`,
    (w) => `Bí kíp nhớ lâu là bỏ vô câu thật! Nghe trọn câu mẫu có ${w.chu_han} nha bạn tui!`,
    (w) => `Pha này hay nè! Coi ${w.chu_han} đứng chung với mấy từ khác tạo thành câu gì nhé!`,
    (w) => `Tăng tốc qua câu giao tiếp thiệt với ${w.chu_han} nào! Nghe thử coi bắt kịp không nhé!`,
    (w) => `Từ ${w.chu_han} mà đi nói chuyện ngoài đời là dùng y chang câu mẫu dưới đây nè!`,
  ],
  3: [
    (w) => `Giờ bật kính lúp lên soi mặt mũi chữ ${w.chu_han} coi nó ghép từ hình gì thú vị nha!`,
    (w) => `Đến tiết mục giải mã tượng hình! Xem chữ ${w.chu_han} trông giống cảnh gì ngoài đời nhé!`,
    (w) => `Thử thách trí tưởng tượng nè! Nhìn các nét của ${w.chu_han} rồi bấm che chữ nhẩm lại nha!`,
    (w) => `Để nhớ mặt ${w.chu_han} cái rụp, xem thử từng bộ ghép lại thành hình gì vui vui nha!`,
    (w) => `Khoan chớp mắt nè! Ngó kỹ thứ tự nét viết của ${w.chu_han} rồi che chữ thử tài trí nhớ nhé!`,
    (w) => `Khúc này giống nhìn tranh đoán chữ lắm nè! Soi cấu tạo chữ ${w.chu_han} coi sao nhé!`,
    (w) => `Bí quyết không bao giờ quên mặt ${w.chu_han} nằm gọn trong mẹo ghép hình dưới đây nè!`,
    (w) => `Nhìn cái là nhớ liền! Xem hình dạng từng phần của ${w.chu_han} rồi tập tưởng tượng nét viết nha!`,
  ],
  4: [
    (w) => `Tới khúc thử giọng ca vàng rồi đây! Bật mic quất thử chữ ${w.chu_han} coi Xiang chấm sao nè!`,
    (w) => `Nãy giờ nghe người ta nói hoài rồi, giờ tới lượt bạn trổ tài đọc ${w.chu_han} nhé!`,
    (w) => `Hít một hơi thật sâu! Mạnh dạn đọc to ${w.chu_han} lên cho chuẩn giọng bản xứ coi nào!`,
    (w) => `Không sợ sai, chỉ sợ ngại nói! Đọc thử ${w.chu_han} một phát cho nóng máy nhé!`,
    (w) => `Thử nghiệm giọng oanh vàng! Ghi âm chữ ${w.chu_han} rồi nghe lại coi có giống mẫu không nha!`,
    (w) => `Bắt chước điệu bộ rồi đọc thiệt tự tin chữ ${w.chu_han} lên nè! Tui đang dỏng tai nghe đó!`,
    (w) => `Khẩu hình chuẩn bị sẵn rồi đúng hông? Đọc ngay chữ ${w.chu_han} cho Xiang trầm trồ coi!`,
    (w) => `Giờ bạn làm thầy giáo đọc thử ${w.chu_han} coi chuẩn cỡ nào nè! Cố lên!`,
  ],
};

const RADICAL_SPEAK_CHARS = new Set(["亻", "讠", "艹", "宀", "氵", "扌", "忄", "广", "厶", "吅", "疋"]);

function joinSpeechWithinLimit(opener, bits, maxLen = 390) {
  let out = opener;
  for (const bit of bits) {
    if (!bit) continue;
    const candidate = `${out} ${bit}`.replace(/\s+/g, " ").trim();
    if (candidate.length <= maxLen) out = candidate;
    else break;
  }
  return out;
}

function buildStep2SpeechText(word, details = []) {
  if (!word) return "";
  const bits = (details || []).slice(0, 5).map((p) => {
    const desc = (p.nghia || "").replace(/[«»→()]/g, " ").replace(/\s+/g, " ").trim();
    return p.chu ? `${p.nhan} là ${p.chu}${desc ? `, nghĩa là ${desc}` : ""}.` : "";
  });
  const sumZh = word.vd_cau || word.chu_han;
  const sumVi = word.vd_nghia || word.nghia;
  if (sumZh && sumVi) bits.push(`Nối cả câu là ${sumZh}, nghĩa là ${sumVi}!`);
  return joinSpeechWithinLimit("Tách từng từ trong câu mẫu nè!", bits);
}

function buildStep3SpeechText(word, idx = 0) {
  if (!word) return "";
  const opener = STEP_POOLS[3][Math.abs(idx) % STEP_POOLS[3].length](word);
  const parts = word.meo_nho_chi_tiet?.cac_phan || [];
  const detailBits = [];

  if (parts.length > 0) {
    parts.slice(0, 3).forEach((p) => {
      const desc = (p.y_nghia || "").replace(/[«»→]/g, " ").replace(/\s+/g, " ").trim();
      if (!desc) return;
      if (RADICAL_SPEAK_CHARS.has(p.chu)) {
        detailBits.push(`${p.nhan}, ${desc}.`);
      } else {
        detailBits.push(`${p.nhan} là ${p.chu}, ${desc}.`);
      }
    });
  } else if (word.meo_nho_chu) {
    detailBits.push(word.meo_nho_chu.replace(/[«»→]/g, " ").trim());
  }

  const writeRaw = (word.cach_viet || "").replace(/[«»→]/g, " ").replace(/\s+/g, " ").trim();
  if (writeRaw) {
    detailBits.push(`Cách viết: ${writeRaw}`);
  }

  // Ghép gọn <= 390 ký tự tại ranh giới câu để không bị cắt ngang giữa chừng
  return joinSpeechWithinLimit(opener, detailBits);
}

function getStepAiPrompt(stepNum, targetWord, targetIdx = 0, totalWords = 8) {
  if (!targetWord) return "";
  if (stepNum === 1) {
    if (targetIdx === 0) {
      return `Mở bát bài mới nào! Từ đầu tiên là ${targetWord.chu_han}, nghĩa là ${targetWord.nghia}. Nghe phát cho mở tai nha!`;
    }
    if (totalWords >= 4 && targetIdx === Math.floor(totalWords / 2)) {
      return `Ồ đi được nửa bài rồi đó, phong độ đang cháy! Chữ giữa đường là ${targetWord.chu_han}, nghĩa là ${targetWord.nghia}. Nghe thử liền nhé!`;
    }
    if (totalWords >= 2 && targetIdx === totalWords - 1) {
      return `Trùm cuối xuất hiện rồi! Chữ cuối cùng ${targetWord.chu_han} nghĩa là ${targetWord.nghia}. Xử gọn nốt là phá đảo bài này luôn!`;
    }
    const pool = STEP_POOLS[1];
    return pool[Math.abs(targetIdx - 1) % pool.length](targetWord);
  }
  if (stepNum === 3) {
    return buildStep3SpeechText(targetWord, targetIdx);
  }
  const pool = STEP_POOLS[stepNum];
  if (!pool) return "";
  return pool[Math.abs(targetIdx) % pool.length](targetWord);
}

function pickFlowLine(pool, word, idx = 0, total = 8) {
  const item = pool[Math.abs(idx) % pool.length];
  return typeof item === "function" ? item(word, idx, total) : item;
}

const TONE_PATHS = {
  1: { d: "M 12 14 L 78 14", sx: 12, sy: 14, ex: 78, ey: 14 },
  2: { d: "M 12 42 Q 46 34 78 14", sx: 12, sy: 42, ex: 78, ey: 14 },
  3: { d: "M 12 44 Q 42 62 78 26", sx: 12, sy: 44, ex: 78, ey: 26 },
  4: { d: "M 12 14 Q 46 32 78 54", sx: 12, sy: 14, ex: 78, ey: 54 },
  0: { d: "M 34 34 L 56 34", sx: 34, sy: 34, ex: 56, ey: 34 },
};

const MOUTH_IMAGES = {
  moi: mouthMoi,
  tron_moi: mouthTronMoi,
  rang: mouthRang,
  luoi_cong: mouthLuoiCong,
  mat_luoi: mouthMatLuoi,
  cuong_hong: mouthCuongHong,
};

function ToneContourSvg({ tone }) {
  const curve = TONE_PATHS[tone] || TONE_PATHS[0];
  return (
    <svg className="st-tone-svg" viewBox="0 0 90 66" aria-hidden="true">
      <line x1="8" y1="14" x2="82" y2="14" className="st-tone-gridline" />
      <line x1="8" y1="34" x2="82" y2="34" className="st-tone-gridline" />
      <line x1="8" y1="54" x2="82" y2="54" className="st-tone-gridline" />
      <path d={curve.d} className={`st-tone-curve${tone === 0 ? " is-neutral" : ""}`} />
      <circle cx={curve.sx} cy={curve.sy} r="3.5" className="st-tone-dot" />
      <circle cx={curve.ex} cy={curve.ey} r="4.5" className="st-tone-dot st-tone-dot--end" />
    </svg>
  );
}

function PronunciationVisual({ guide }) {
  if (!guide?.length) return null;
  const single = guide.length === 1;
  return (
    <div className="st-guide-visual" aria-label="Minh họa khẩu hình và đường thanh điệu">
      <div className={`st-syl-grid${single ? " is-single" : ""}`}>
        {guide.map((item, idx) => (
          <div key={`${item.am_tiet}-${idx}`} className={`st-syl-card${single ? " is-single" : ""}`}>
            <img
              className="st-syl-card__img"
              src={MOUTH_IMAGES[item.nhom_khau_hinh] || mouthMoi}
              alt={`Khẩu hình phát âm ${item.am_tiet}`}
            />
            <div className="st-syl-card__info">
              <div className="st-syl-card__top">
                <strong className="st-syl-card__py">{item.am_tiet}</strong>
                <span className="st-syl-card__tone">{item.ten_thanh}</span>
              </div>
              <div className="st-syl-card__pitch">
                <ToneContourSvg tone={item.thanh} />
                <div className="st-pitch-labels" aria-hidden="true">
                  <span>Cao</span>
                  <span>Thấp</span>
                </div>
              </div>
              <p className="st-syl-card__cue">{item.khau_hinh}</p>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

export default function StudyLessonPage({ mode }) {
  const { capId, baiSo } = useParams();
  const { token } = useAuth();
  const lessonNum = Number(baiSo) || 1;
  const levelId = capId ? Number(capId) : null;

  const { data, error, loading } = useRequest(
    (signal) =>
      mode === "nhap_mon"
        ? getZeroLesson(token, lessonNum, signal)
        : getHskStudyLesson(token, levelId, lessonNum, signal),
    [token, mode, levelId, lessonNum]
  );

  // stage: "intro" | "picker" | "knowledge" | "word" | "done"
  const [stage, setStage] = useState("intro");
  const [studyFlow, setStudyFlow] = useState("sequential"); // "sequential" | "pick"
  const [wordIdx, setWordIdx] = useState(0);
  const [subStep, setSubStep] = useState(1); // 1: Nghe | 2: Đọc câu | 3: Viết | 4: Nói
  const [wordProgress, setWordProgress] = useState({});
  const [showAmBoi, setShowAmBoi] = useState(true);

  // Giọng AI, nhịp độ đọc & nút Mic nói chuyện trực tiếp với AI
  const [aiVoiceOn, setAiVoiceOn] = useState(readVoicePref);
  const aiVoiceRef = useRef(aiVoiceOn);
  aiVoiceRef.current = aiVoiceOn;

  const [aiRate, setAiRate] = useState(readRatePref);
  const aiRateRef = useRef(aiRate);
  aiRateRef.current = aiRate;

  const [aiSpeaking, setAiSpeaking] = useState(false);
  const aiSpeakingRef = useRef(false);
  const [aiMicListening, setAiMicListening] = useState(false);
  const [aiAnswering, setAiAnswering] = useState(false);
  const [aiBubble, setAiBubble] = useState(null); // { question, answer, error }
  const aiAskGenRef = useRef(0);
  const aiSpeechRecRef = useRef(null);
  const aiTranscriptRef = useRef("");
  const aiRecorderRef = useRef(null);
  const aiStreamRef = useRef(null);
  const aiChunksRef = useRef([]);
  const micDownAtRef = useRef(0);

  // Trạng thái Bước 1–5 của từ đang học
  const [playingSample, setPlayingSample] = useState(false);
  const [hideWriteChar, setHideWriteChar] = useState(false);
  const [writeReplay, setWriteReplay] = useState(0);
  const [speakSilentCount, setSpeakSilentCount] = useState(0);
  const [recordingSpeak, setRecordingSpeak] = useState(false);
  const [recUrl, setRecUrl] = useState("");
  const [recErr, setRecErr] = useState("");
  const [speakFeedback, setSpeakFeedback] = useState(null);
  const [checkingSpeak, setCheckingSpeak] = useState(false);
  const [slowMouth, setSlowMouth] = useState(false);
  const [mouthPaused, setMouthPaused] = useState(false);

  const mouthVideoRef = useRef(null);
  const recPlayRef = useRef(null);
  const activeViewRef = useRef({ stage, wordIdx, subStep });
  activeViewRef.current = { stage, wordIdx, subStep };
  const recorderRef = useRef(null);
  const streamRef = useRef(null);
  const chunksRef = useRef([]);
  const speakRecRef = useRef(null);
  const heardSpeakRef = useRef("");
  const speakConfRef = useRef(null);
  const recStartAtRef = useRef(0);
  const lastSpeakRef = useRef(null); // { word, wavBlob, filename, heardText, confidence, durationMs }
  const celebrateGenRef = useRef(0);

  const [savingDone, setSavingDone] = useState(false);
  const [doneResult, setDoneResult] = useState(null);
  const [saveErr, setSaveErr] = useState("");
  const [isCompleted, setIsCompleted] = useState(false);

  const stopRecordedPlayback = useCallback(() => {
    const el = recPlayRef.current;
    if (el && !el.paused) {
      try {
        el.pause();
      } catch {
        /* ignore */
      }
    }
  }, []);

  const stopAiAndSampleOnly = useCallback(() => {
    stopAllAudio();
    aiSpeakingRef.current = false;
    setAiSpeaking(false);
    setPlayingSample(false);
  }, []);

  const stopAiSpeechNow = useCallback(() => {
    stopAiAndSampleOnly();
    stopRecordedPlayback();
  }, [stopAiAndSampleOnly, stopRecordedPlayback]);

  const cancelPendingAiAsk = useCallback(() => {
    aiAskGenRef.current += 1;
    setAiAnswering(false);
    setAiMicListening(false);
    if (aiSpeechRecRef.current) {
      try {
        aiSpeechRecRef.current.stop();
      } catch {
        /* ignore */
      }
    }
    if (aiRecorderRef.current && aiRecorderRef.current.state !== "inactive") {
      try {
        aiRecorderRef.current.stop();
      } catch {
        /* ignore */
      }
    }
  }, []);

  const playSampleQuick = useCallback((zhText) => {
    stopRecordedPlayback();
    aiSpeakingRef.current = false;
    setAiSpeaking(false);
    setPlayingSample(false);
    playChineseAudio(zhText, null, null, aiRateRef.current);
  }, [stopRecordedPlayback]);

  const speakAi = useCallback((message, onDone = null, forcePlay = false, silentDelayMs = 500) => {
    stopRecordedPlayback();
    const shouldPlay = forcePlay || aiVoiceRef.current;
    if (!shouldPlay) {
      aiSpeakingRef.current = false;
      setAiSpeaking(false);
      if (onDone) scheduleAfter(silentDelayMs, onDone);
      return;
    }
    aiSpeakingRef.current = false;
    setAiSpeaking(false);
    playAiVoice(
      message,
      true,
      () => {
        aiSpeakingRef.current = false;
        setAiSpeaking(false);
        onDone?.();
      },
      aiRateRef.current,
      token,
      () => {
        aiSpeakingRef.current = true;
        setAiSpeaking(true);
      }
    );
  }, [stopRecordedPlayback, token]);

  const resetWordSubState = useCallback(() => {
    setPlayingSample(false);
    setHideWriteChar(false);
    setWriteReplay(0);
    setSpeakSilentCount(0);
    setRecordingSpeak(false);
    setRecErr("");
    setSpeakFeedback(null);
    setCheckingSpeak(false);
    setSlowMouth(false);
    setMouthPaused(false);
    lastSpeakRef.current = null;
    setRecUrl((old) => {
      if (old) URL.revokeObjectURL(old);
      return "";
    });
  }, []);

  useEffect(() => () => {
    stopAllAudio();
    if (streamRef.current) streamRef.current.getTracks().forEach((t) => t.stop());
    if (aiStreamRef.current) aiStreamRef.current.getTracks().forEach((t) => t.stop());
    if (aiSpeechRecRef.current) {
      try {
        aiSpeechRecRef.current.stop();
      } catch {
        /* ignore */
      }
    }
    if (speakRecRef.current) {
      try {
        speakRecRef.current.stop();
      } catch {
        /* ignore */
      }
    }
  }, []);

  useEffect(() => {
    if (!data) return;
    celebrateGenRef.current += 1;
    cancelPendingAiAsk();
    stopAiSpeechNow();
    setStage("intro");
    setStudyFlow("sequential");
    setWordIdx(0);
    setSubStep(1);
    setWordProgress({});
    setShowAmBoi(data.cap_thu_tu <= 2);
    setAiBubble(null);
    setDoneResult(null);
    setSaveErr("");
    setIsCompleted(Boolean(data.da_hoc));
    resetWordSubState();
  }, [data, resetWordSubState, stopAiSpeechNow, cancelPendingAiAsk]);

  // Nạp trước nhẹ nhàng âm thanh bước tiếp theo và từ hiện tại để chuyển bước / nghe mẫu gần như tức thì
  useEffect(() => {
    if (!data?.the_tu?.length) return;
    const words = data.the_tu;
    const cur = words[wordIdx];
    if (stage === "intro") {
      if (words[0]?.chu_han) prefetchAudioUrl(pronounceUrl(words[0].chu_han));
      return;
    }
    if (stage === "knowledge") {
      if (aiVoiceOn && words[0]) prefetchAiText(getStepAiPrompt(1, words[0], 0, words.length), token);
      if (words[0]?.chu_han) prefetchAudioUrl(pronounceUrl(words[0].chu_han));
      return;
    }
    if (stage === "word" && cur) {
      if (cur.chu_han) prefetchAudioUrl(pronounceUrl(cur.chu_han));
      const exZh = cur.vd_cau || cur.chu_han;
      if (cur.vd_audio) prefetchAudioUrl(mediaUrl(cur.vd_audio));
      else if (exZh) prefetchAudioUrl(pronounceUrl(exZh));
      (cur.buoc2_phan_tich_chi_tiet || []).forEach((part) => {
        if (part?.chu) prefetchAudioUrl(pronounceUrl(part.chu));
      });
      if (subStep === 2 && aiVoiceOn) {
        prefetchAiText(buildStep2SpeechText(cur, cur.buoc2_phan_tich_chi_tiet || []), token);
      }

      if (aiVoiceOn) {
        if (subStep < 4) {
          prefetchAiText(getStepAiPrompt(subStep + 1, cur, wordIdx, words.length), token);
        } else if (subStep === 4) {
          prefetchAiText(pickFlowLine(PRAISE_POOL, cur, wordIdx, words.length), token);
          if (words[wordIdx + 1]) {
            prefetchAiText(getStepAiPrompt(1, words[wordIdx + 1], wordIdx + 1, words.length), token);
          }
        }
      }
    }
    if (stage === "celebrate" && words[wordIdx + 1]) {
      const nxt = words[wordIdx + 1];
      if (nxt.chu_han) prefetchAudioUrl(pronounceUrl(nxt.chu_han));
      if (aiVoiceOn) prefetchAiText(getStepAiPrompt(1, nxt, wordIdx + 1, words.length), token);
    }
  }, [data, stage, wordIdx, subStep, aiVoiceOn, token]);

  function toggleAiVoice() {
    const next = !aiVoiceRef.current;
    aiVoiceRef.current = next;
    setAiVoiceOn(next);
    // Chỉ dừng giọng AI nếu đang nói, không làm kẹt nút nghe mẫu tiếng Trung
    if (!next && aiSpeakingRef.current) {
      stopAiAndSampleOnly();
    }
    try {
      localStorage.setItem(AI_VOICE_KEY, next ? "1" : "0");
    } catch {
      /* ignore */
    }
  }

  function cycleAiRate() {
    const idx = AI_RATE_OPTIONS.findIndex((o) => o.value === aiRateRef.current);
    const next = AI_RATE_OPTIONS[(idx + 1) % AI_RATE_OPTIONS.length].value;
    aiRateRef.current = next;
    setAiRate(next);
    applyLivePlaybackRate(next);
    try {
      localStorage.setItem(AI_RATE_KEY, String(next));
    } catch {
      /* ignore */
    }
  }

  const buildStudyContextPayload = useCallback(() => {
    const words = data?.the_tu || [];
    const cur = words[wordIdx];
    const stepNames = {
      1: "Bước 1: Nghe phát âm",
      2: "Bước 2: Nghe và đọc câu ví dụ",
      3: "Bước 3: Nhận biết mặt chữ & cách viết",
      4: "Bước 4: Thực hành nói",
    };
    const buocSo = stage === "word" ? subStep : 0;
    const buocTen =
      stage === "word"
        ? stepNames[subStep] || `Bước ${subStep}`
        : stage === "knowledge"
          ? "Giải thích kiến thức"
          : stage === "done"
            ? "Hoàn thành bài học"
            : "Mở đầu bài học";

    const chiTiet = {
      bai_ten: data?.ten || "",
      buoc_so: buocSo,
      buoc_ten: buocTen,
      chu_han: stage === "word" && cur ? cur.chu_han || "" : "",
      pinyin: stage === "word" && cur ? cur.pinyin || "" : "",
      pinyin_so: stage === "word" && cur ? cur.pinyin_so || "" : "",
      am_boi: stage === "word" && cur ? cur.am_boi || "" : "",
      ghi_chu: stage === "word" && cur ? cur.ghi_chu || "" : "",
      nghia: stage === "word" && cur ? cur.nghia || "" : "",
      vd_cau: stage === "word" && cur ? cur.vd_cau || "" : "",
      vd_pinyin: stage === "word" && cur ? cur.vd_pinyin || "" : "",
      vd_nghia: stage === "word" && cur ? cur.vd_nghia || "" : "",
    };

    const ctx = [
      `Bài đang học: ${data?.ten || ""} (${data?.ten_cap_do || ""})`,
      `Đang ở: ${buocTen}`,
      cur && stage === "word"
        ? `Từ hiện tại: ${cur.chu_han} (${cur.pinyin}, âm gần tiếng Việt: ${cur.am_boi || "không có"}, ghi chú: ${cur.ghi_chu || "không có"}) = ${cur.nghia}. Câu ví dụ: ${cur.vd_cau || ""} (${cur.vd_nghia || ""})`
        : `Mục tiêu bài: ${data?.muc_tieu || data?.mo_ta || ""}`,
    ].join("\n");

    return { chiTiet, ctx };
  }, [data, wordIdx, stage, subStep]);

  // Nút Mic góc trên: vừa ghi âm WAV thật vừa chạy SpeechRecognition -> thả/dừng là AI nghe và trả lời ngay
  async function sendVoiceQuestionToAi(questionText, askGen = null) {
    const q = (questionText || "").trim();
    if (!q || !data) return;
    const myAskGen = askGen ?? ++aiAskGenRef.current;
    const { chiTiet, ctx } = buildStudyContextPayload();

    setAiAnswering(true);
    setAiBubble({ question: q, answer: "", error: "" });
    try {
      const res = await askStudyAi(token, ctx, [{ vai: "hoc_vien", noi_dung: q.slice(0, 400) }], chiTiet);
      if (myAskGen !== aiAskGenRef.current) return;
      const ans = res.tra_loi || "";
      setAiBubble({ question: q, answer: ans, error: "" });
      if (ans) speakAi(ans);
    } catch (err) {
      if (myAskGen !== aiAskGenRef.current) return;
      setAiBubble({
        question: q,
        answer: "",
        error: err?.message || "Xiang chưa trả lời được, bạn thử hỏi lại nhé.",
      });
    } finally {
      if (myAskGen === aiAskGenRef.current) setAiAnswering(false);
    }
  }

  async function sendRecordedQuestionToAi(rawBlob, askGen = null) {
    if (!rawBlob || !data) return;
    const myAskGen = askGen ?? ++aiAskGenRef.current;
    const { chiTiet, ctx } = buildStudyContextPayload();
    setAiAnswering(true);
    setAiBubble({ question: "Đang nghe câu hỏi trong bản ghi âm…", answer: "", error: "" });
    try {
      const encoded = await encodeAudioBlobToWav(rawBlob, "question");
      if (myAskGen !== aiAskGenRef.current) return;
      if (encoded.rms < 0.0015) {
        setAiBubble({
          question: "",
          answer: "",
          error: "Micro thu quá nhỏ hoặc chưa có tiếng. Bạn nói gần micro hơn rồi thử lại nhé.",
        });
        return;
      }
      const fd = new FormData();
      fd.append("audio", encoded.blob, encoded.filename);
      fd.append("ngu_canh", ctx);
      fd.append("bai_ten", chiTiet.bai_ten);
      fd.append("buoc_so", String(chiTiet.buoc_so));
      fd.append("buoc_ten", chiTiet.buoc_ten);
      fd.append("chu_han", chiTiet.chu_han);
      fd.append("pinyin", chiTiet.pinyin);
      fd.append("pinyin_so", chiTiet.pinyin_so);
      fd.append("am_boi", chiTiet.am_boi);
      fd.append("ghi_chu", chiTiet.ghi_chu);
      fd.append("nghia", chiTiet.nghia);
      fd.append("vd_cau", chiTiet.vd_cau);
      fd.append("vd_pinyin", chiTiet.vd_pinyin);
      fd.append("vd_nghia", chiTiet.vd_nghia);

      const res = await askStudyByVoice(token, fd);
      if (myAskGen !== aiAskGenRef.current) return;
      const ans = res.tra_loi || "";
      setAiBubble({ question: res.cau_hoi || "Câu hỏi giọng nói", answer: ans, error: "" });
      if (ans) speakAi(ans);
    } catch (err) {
      if (myAskGen !== aiAskGenRef.current) return;
      setAiBubble({
        question: "",
        answer: "",
        error: err?.message || "Chưa nghe rõ câu hỏi, bạn thử lại nhé.",
      });
    } finally {
      if (myAskGen === aiAskGenRef.current) setAiAnswering(false);
    }
  }

  async function startDirectAiMic() {
    if (aiAnswering || aiMicListening) return;
    stopAiSpeechNow();
    aiTranscriptRef.current = "";
    const myAskGen = ++aiAskGenRef.current;

    const hasMedia =
      typeof navigator !== "undefined" && navigator.mediaDevices?.getUserMedia && typeof MediaRecorder !== "undefined";
    const SpeechRec =
      typeof window !== "undefined" && (window.SpeechRecognition || window.webkitSpeechRecognition);

    if (!hasMedia && !SpeechRec) {
      setAiBubble({
        question: "",
        answer: "",
        error: "Trình duyệt chưa hỗ trợ thu âm micro.",
      });
      return;
    }

    setAiMicListening(true);
    setAiBubble({ question: "Đang nghe bạn nói…", answer: "", error: "" });

    // Ghi âm thật bằng MediaRecorder để AI luôn nghe được kể cả khi SpeechRecognition không hoạt động trên laptop
    if (hasMedia) {
      try {
        const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
        if (myAskGen !== aiAskGenRef.current) {
          stream.getTracks().forEach((t) => t.stop());
          return;
        }
        aiStreamRef.current = stream;
        aiChunksRef.current = [];
        const mr = new MediaRecorder(stream);
        aiRecorderRef.current = mr;
        mr.ondataavailable = (ev) => {
          if (ev.data && ev.data.size > 0) aiChunksRef.current.push(ev.data);
        };
        mr.onstop = () => {
          const rawBlob = new Blob(aiChunksRef.current, { type: mr.mimeType || "audio/webm" });
          stream.getTracks().forEach((t) => t.stop());
          aiStreamRef.current = null;
          setTimeout(() => {
            if (myAskGen !== aiAskGenRef.current) return;
            const text = aiTranscriptRef.current;
            if (text) {
              sendVoiceQuestionToAi(text, myAskGen);
            } else if (rawBlob.size > 800) {
              sendRecordedQuestionToAi(rawBlob, myAskGen);
            } else {
              setAiBubble(null);
            }
          }, 40);
        };
        mr.start();
      } catch {
        if (myAskGen !== aiAskGenRef.current) return;
        setAiMicListening(false);
        setAiBubble({
          question: "",
          answer: "",
          error: "Không mở được micro. Hãy cấp quyền micro trong trình duyệt nhé.",
        });
        return;
      }
    }

    if (SpeechRec) {
      try {
        const rec = new SpeechRec();
        rec.lang = "vi-VN";
        rec.interimResults = true;
        rec.maxAlternatives = 1;
        aiSpeechRecRef.current = rec;
        rec.onresult = (ev) => {
          if (myAskGen !== aiAskGenRef.current) return;
          let full = "";
          for (let i = 0; i < ev.results.length; i += 1) {
            full += ev.results[i][0]?.transcript || "";
          }
          aiTranscriptRef.current = full.trim();
          if (aiTranscriptRef.current) {
            setAiBubble({ question: aiTranscriptRef.current, answer: "", error: "" });
          }
        };
        rec.onerror = () => {
          /* không báo lỗi sớm: khi dừng ghi âm sẽ tự chuyển sang gửi file WAV cho AI nghe trực tiếp */
        };
        rec.onend = () => {
          if (!hasMedia) {
            setAiMicListening(false);
            if (myAskGen !== aiAskGenRef.current) return;
            if (aiTranscriptRef.current) sendVoiceQuestionToAi(aiTranscriptRef.current, myAskGen);
            else setAiBubble(null);
          }
        };
        rec.start();
      } catch {
        /* không bắt buộc */
      }
    }
  }

  function stopDirectAiMic() {
    unlockAudioPlayback();
    setAiMicListening(false);
    if (aiSpeechRecRef.current) {
      try {
        aiSpeechRecRef.current.stop();
      } catch {
        /* ignore */
      }
    }
    if (aiRecorderRef.current && aiRecorderRef.current.state !== "inactive") {
      try {
        aiRecorderRef.current.stop();
      } catch {
        /* ignore */
      }
    }
  }

  function handleMicPointerDown() {
    if (aiAnswering) return;
    if (aiMicListening) {
      stopDirectAiMic();
      return;
    }
    micDownAtRef.current = Date.now();
    startDirectAiMic();
  }

  function handleMicPointerUp() {
    // Nếu giữ nút >= 450ms -> kiểu nhấn giữ rồi thả để gửi ngay; nếu chạm nhanh -> để micro tự nghe tới khi nói xong
    if (aiMicListening && Date.now() - micDownAtRef.current >= 450) {
      stopDirectAiMic();
    }
  }

  function startLessonSequential() {
    if (!data) return;
    cancelPendingAiAsk();
    stopAiSpeechNow();
    setStudyFlow("sequential");
    setWordIdx(0);
    setSubStep(1);
    resetWordSubState();
    setStage("knowledge");
  }

  function openReviewPicker() {
    celebrateGenRef.current += 1;
    cancelPendingAiAsk();
    stopAiSpeechNow();
    setStudyFlow("pick");
    setStage("picker");
  }

  const goToSubStep = useCallback(
    (stepNum, targetWord, targetIdx = wordIdx) => {
      cancelPendingAiAsk();
      stopAiSpeechNow();
      setSubStep(stepNum);
      setHideWriteChar(false);
      setWriteReplay(0);
      const total = data?.the_tu?.length || 8;
      const msg = getStepAiPrompt(stepNum, targetWord, targetIdx, total);
      if (msg) speakAi(msg);
    },
    [cancelPendingAiAsk, stopAiSpeechNow, speakAi, wordIdx, data]
  );

  function goToWord(idx, stepNum = 1) {
    celebrateGenRef.current += 1;
    cancelPendingAiAsk();
    stopAiSpeechNow();
    setWordIdx(idx);
    resetWordSubState();
    setStage("word");
    const targetWord = data?.the_tu?.[idx];
    goToSubStep(stepNum, targetWord, idx);
  }

  // Khi bấm nút "Tuyệt vời! Sang từ tiếp theo": bật khung khích lệ + đọc câu khen rồi chừa nhịp thở ngắn trước khi sang từ mới
  function celebrateAndAdvance(targetWord, idx) {
    cancelPendingAiAsk();
    stopAiSpeechNow();
    celebrateGenRef.current += 1;
    const myGen = celebrateGenRef.current;
    setStage("celebrate");
    const total = data?.the_tu?.length || 8;
    const msg = pickFlowLine(PRAISE_POOL, targetWord, idx, total);
    const advanceIfCurrent = () => {
      if (celebrateGenRef.current === myGen) {
        goToWord(idx + 1, 1);
      }
    };
    if (aiVoiceRef.current) {
      speakAi(
        msg,
        () => {
          scheduleAfter(650, advanceIfCurrent);
        },
        false,
        1400
      );
    } else {
      speakAi(msg, advanceIfCurrent, false, 1400);
    }
  }

  function updateCurrentWordProgress(han, patch) {
    setWordProgress((prev) => ({
      ...prev,
      [han]: { ...(prev[han] || {}), ...patch },
    }));
  }

  // BƯỚC 1: Nghe phát âm — chờ phát hết tiếng Trung chuẩn (`onended`), KHÔNG xen giọng AI cắt ngang audio
  function handleStep1Listen(word) {
    stopRecordedPlayback();
    aiSpeakingRef.current = false;
    setAiSpeaking(false);
    setPlayingSample(true);
    playChineseAudio(
      word.chu_han,
      null,
      () => {
        setPlayingSample(false);
        updateCurrentWordProgress(word.chu_han, { da_nghe: true });
      },
      aiRateRef.current
    );
  }

  // BƯỚC 2: Nghe và đọc câu ví dụ — phát trọn câu tiếng Trung, xong mới mở Tiếp tục để không chen ngang
  function handleStep2ListenSentence(word) {
    stopRecordedPlayback();
    aiSpeakingRef.current = false;
    setAiSpeaking(false);
    setPlayingSample(true);
    const zh = word.vd_cau || word.chu_han;
    playChineseAudio(
      zh,
      word.vd_audio || null,
      () => {
        setPlayingSample(false);
        updateCurrentWordProgress(word.chu_han, { da_doc: true });
      },
      aiRateRef.current
    );
  }

  const isSameView = (snap) =>
    activeViewRef.current.stage === snap.stage &&
    activeViewRef.current.wordIdx === snap.wordIdx &&
    activeViewRef.current.subStep === snap.subStep;

  // BƯỚC 4: Chuyển sang WAV 16kHz -> gửi trực tiếp lên máy chủ để AI nghe & phân tích phát âm/thanh điệu trung thực
  async function analyzeWavSpeakingPayload(payload, startedAtOverride = null) {
    if (!payload) return;
    const { word, wavBlob, filename, heardText, confidence, durationMs } = payload;
    const startedAt = startedAtOverride || { ...activeViewRef.current };
    setCheckingSpeak(true);
    try {
      const formData = new FormData();
      formData.append("audio", wavBlob, filename || "record.wav");
      formData.append("chu_han", word.chu_han);
      formData.append("pinyin", word.pinyin || "");
      formData.append("nghe_duoc_trinh_duyet", heardText || "");
      if (typeof confidence === "number" && confidence > 0) formData.append("do_tin_cay", String(confidence));
      if (durationMs > 0) formData.append("thoi_luong_ms", String(durationMs));

      const fb = await checkSpeakingAudio(token, formData);
      updateCurrentWordProgress(word.chu_han, { da_noi: true });
      if (isSameView(startedAt)) {
        setSpeakFeedback(fb);
        if (fb?.nhan_xet) speakAi(fb.nhan_xet);
      }
    } catch {
      const fallback = {
        muc: "can_cai_thien",
        nghe_duoc: "",
        diem_tot: "Đã thu và lưu thành công bản ghi âm giọng nói của bạn.",
        can_cai_thien: `Kết nối tới AI đang tạm gián đoạn. Bạn bấm nghe lại giọng mình và so với mẫu (${word.pinyin}), hoặc bấm Phân tích lại nhé.`,
        nhan_xet: "Mình đã giữ bản ghi âm của bạn rồi, nhưng AI vừa bị gián đoạn kết nối. Bạn bấm Phân tích lại hoặc nghe đối chiếu với mẫu nhé!",
        goi_y: "",
        nguon: "loi_ket_noi",
      };
      updateCurrentWordProgress(word.chu_han, { da_noi: true });
      if (isSameView(startedAt)) {
        setSpeakFeedback(fallback);
        speakAi(fallback.nhan_xet);
      }
    } finally {
      if (isSameView(startedAt)) setCheckingSpeak(false);
    }
  }

  async function requestSpeakingAdvice(word, rawBlob, heardText, confidence, durationMs, startedAt) {
    if (!isSameView(startedAt)) return;
    setCheckingSpeak(true);
    const encoded = await encodeAudioBlobToWav(rawBlob, "record");
    if (!isSameView(startedAt)) return;
    const effectiveDuration = encoded.durationMs || durationMs;
    const payload = {
      word,
      wavBlob: encoded.blob,
      filename: encoded.filename,
      heardText,
      confidence,
      durationMs: effectiveDuration,
    };
    lastSpeakRef.current = payload;

    // Nếu micro thực sự chỉ thu được im lặng tuyệt đối (lần 1 nhắc nói to hơn; lần 2 tự mở qua bước để không bị kẹt vì phần cứng)
    if (encoded.rms < 0.0012 && !heardText) {
      const nextSilent = speakSilentCount + 1;
      setSpeakSilentCount(nextSilent);
      const silentUnlock = nextSilent >= 2;
      if (silentUnlock) updateCurrentWordProgress(word.chu_han, { da_noi: true });
      const silentFb = {
        muc: silentUnlock ? "can_cai_thien" : "thu_lai",
        nghe_duoc: "",
        diem_tot: "",
        can_cai_thien: silentUnlock
          ? "Micro trên thiết bị thu khá nhỏ hoặc chưa nhận tín hiệu âm thanh."
          : "Âm lượng thu được từ micro quá nhỏ hoặc im lặng.",
        nhan_xet: silentUnlock
          ? "Không sao đâu! Có vẻ micro trên máy đang thu rất nhỏ. Bạn đã nghe mẫu và thử đọc rồi nên cứ bấm chuyển bước tiếp theo nhé!"
          : "Micro vừa rồi thu tiếng hơi nhỏ quá. Bạn hãy nói to hơn, gần micro hơn rồi bấm Ghi âm lại nhé!",
        goi_y: `Pinyin chuẩn: ${word.pinyin}`,
        nguon: "am_luong_thap",
      };
      setSpeakFeedback(silentFb);
      setCheckingSpeak(false);
      speakAi(silentFb.nhan_xet);
      return;
    }

    await analyzeWavSpeakingPayload(payload, startedAt);
  }

  async function startStep4Record(word) {
    const startedAt = { ...activeViewRef.current };
    setRecErr("");
    setSpeakFeedback(null);
    heardSpeakRef.current = "";
    speakConfRef.current = null;
    recStartAtRef.current = Date.now();
    stopAiSpeechNow();

    if (typeof navigator === "undefined" || !navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === "undefined") {
      setRecErr("Trình duyệt chưa hỗ trợ ghi âm. Bạn bấm Nghe mẫu rồi tự đọc theo và chuyển sang từ tiếp theo nhé.");
      updateCurrentWordProgress(word.chu_han, { da_noi: true });
      return;
    }

    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      if (!isSameView(startedAt)) {
        stream.getTracks().forEach((t) => t.stop());
        return;
      }
      streamRef.current = stream;
      chunksRef.current = [];
      const mr = new MediaRecorder(stream);
      recorderRef.current = mr;
      mr.ondataavailable = (ev) => {
        if (ev.data && ev.data.size > 0) chunksRef.current.push(ev.data);
      };
      mr.onstop = () => {
        const durationMs = Math.max(1, Date.now() - recStartAtRef.current);
        const blob = new Blob(chunksRef.current, { type: mr.mimeType || "audio/webm" });
        stream.getTracks().forEach((t) => t.stop());
        streamRef.current = null;
        if (!isSameView(startedAt)) return;
        const nextUrl = URL.createObjectURL(blob);
        setRecUrl((old) => {
          if (old) URL.revokeObjectURL(old);
          return nextUrl;
        });
        // Chờ 280ms để SpeechRecognition (nếu có) trả kịp dữ liệu phụ trước khi gửi file ghi âm thật lên server
        setTimeout(() => {
          if (!isSameView(startedAt)) return;
          requestSpeakingAdvice(word, blob, heardSpeakRef.current, speakConfRef.current, durationMs, startedAt);
        }, 280);
      };
      mr.start();
      setRecordingSpeak(true);

      const SpeechRec =
        typeof window !== "undefined" && (window.SpeechRecognition || window.webkitSpeechRecognition);
      if (SpeechRec) {
        try {
          const sr = new SpeechRec();
          sr.lang = "zh-CN";
          sr.interimResults = false;
          sr.maxAlternatives = 1;
          sr.onresult = (ev) => {
            const alt = ev.results?.[0]?.[0];
            heardSpeakRef.current = alt?.transcript || "";
            speakConfRef.current = typeof alt?.confidence === "number" ? alt.confidence : null;
          };
          sr.onerror = () => {};
          speakRecRef.current = sr;
          sr.start();
        } catch {
          /* không bắt buộc */
        }
      }
    } catch {
      setRecErr("Không mở được micro. Hãy cho phép quyền micro trong trình duyệt hoặc bấm chuyển từ tiếp theo.");
      updateCurrentWordProgress(word.chu_han, { da_noi: true });
    }
  }

  function stopStep4Record() {
    unlockAudioPlayback();
    if (speakRecRef.current) {
      try {
        speakRecRef.current.stop();
      } catch {
        /* ignore */
      }
    }
    if (recorderRef.current && recorderRef.current.state !== "inactive") {
      recorderRef.current.stop();
    }
    setRecordingSpeak(false);
  }

  async function finishWholeLesson() {
    if (!data || savingDone) return;
    cancelPendingAiAsk();
    stopAiSpeechNow();
    setSavingDone(true);
    setSaveErr("");
    const payload = (data.the_tu || []).map((w) => {
      const p = wordProgress[w.chu_han] || {};
      return {
        chu_han: w.chu_han,
        da_nghe: Boolean(p.da_nghe),
        da_doc: Boolean(p.da_doc),
        da_viet: Boolean(p.da_viet),
        viet_nhap: p.viet_nhap || "",
        da_noi: Boolean(p.da_noi),
      };
    });
    try {
      const res = await completeStudyLesson(token, {
        loai: data.loai,
        cap_do_id: data.cap_do_id,
        bai_so: data.bai_so,
        ket_qua_tu: payload,
      });
      setIsCompleted(true);
      setDoneResult(res);
      setStage("done");
      window.dispatchEvent(new Event("xianglingo:stats"));
      if (res.cap_moi_mo) {
        speakAi(`Úi giời ơi đỉnh quá trời đất ơi! Xong bài ${data.bai_so} còn mở khóa luôn ${res.cap_moi_mo.ten} nữa chứ! Hết nước chấm luôn!`);
      } else {
        speakAi(`Hoàn thành xong bài ${data.bai_so} rồi nè bạn tui ơi! Bữa nay học sung sức hết phần thiên hạ luôn đó!`);
      }
    } catch (err) {
      setSaveErr(err?.message || "Chưa lưu được hoàn thành bài học, bạn kiểm tra lại các bước nhé.");
    } finally {
      setSavingDone(false);
    }
  }

  if (loading && !data) {
    return (
      <section className="xc st-page">
        <p className="xc-muted">Đang mở bài học…</p>
      </section>
    );
  }

  if (error) {
    return (
      <section className="xc st-page">
        <Link className="st-back" to="/hoc-vien/hoc-bai">
          <Icon name="arrowLeft" size={16} /> Quay lại trang Học bài
        </Link>
        <p role="alert">{error}</p>
      </section>
    );
  }

  if (!data) {
    return (
      <section className="xc st-page">
        <div className="xc-empty">
          <p>Không có dữ liệu bài học.</p>
        </div>
      </section>
    );
  }

  const words = data.the_tu || [];
  const totalWords = words.length;
  const word = words[wordIdx] || null;
  const backToLevel =
    data.loai === "nhap_mon" ? "/hoc-vien/hoc-bai/nhap-mon" : `/hoc-vien/hoc-bai/cap/${data.cap_do_id}`;
  const nextHref =
    data.bai_so < data.tong_bai
      ? data.loai === "nhap_mon"
        ? `/hoc-vien/hoc-bai/nhap-mon/${data.bai_so + 1}`
        : `/hoc-vien/hoc-bai/cap/${data.cap_do_id}/${data.bai_so + 1}`
      : null;

  const isLastWord = wordIdx + 1 >= totalWords;
  const wp = (word && wordProgress[word.chu_han]) || {};
  const step1CanNext = studyFlow === "pick" || Boolean(wp.da_nghe);
  const step2CanNext = studyFlow === "pick" || Boolean(wp.da_doc);
  const step4CanNext = studyFlow === "pick" || Boolean(wp.da_noi);
  const step2Parts = word?.buoc2_phan_tich?.length
    ? word.buoc2_phan_tich
    : word
      ? [`${word.chu_han} (${word.pinyin}) = ${word.nghia}`]
      : [];
  const step2Details = word?.buoc2_phan_tich_chi_tiet?.length
    ? word.buoc2_phan_tich_chi_tiet
    : step2Parts.map((raw, idx) => {
        const [left = raw, right = ""] = raw.split(/\s*=\s*/);
        const pyMatch = left.match(/^([^\s(]+)\s*\(([^)]+)\)/);
        return {
          nhan: `Từ ${idx + 1}`,
          chu: pyMatch ? pyMatch[1] : left.trim(),
          pinyin: pyMatch ? pyMatch[2] : "",
          nghia: right.trim(),
        };
      });
  const step4ToneDesc = word?.huong_dan_phat_am?.[0]?.ten_thanh || "";
  const step4MouthDesc = word?.huong_dan_phat_am?.[0]?.khau_hinh || "";

  return (
    <section className="xc st-page">
      {/* THANH TRÊN CÙNG: QUAY LẠI DANH SÁCH BÀI · BẬT/TẮT GIỌNG AI · DỪNG ĐỌC · MIC HỎI AI */}
      <div className="st-top-bar">
        <Link className="st-back" to={backToLevel}>
          <Icon name="arrowLeft" size={16} /> Danh sách bài ({data.ten_cap_do})
        </Link>
        <div className="st-top-acts">
          {aiSpeaking && (
            <button type="button" className="st-audio-btn st-audio-btn--rec" onClick={stopAiSpeechNow}>
              <Icon name="stop" size={16} /> Dừng AI nói
            </button>
          )}
          <button
            type="button"
            className={`st-audio-btn${aiRate !== 1 ? " is-voice-on" : ""}`}
            onClick={cycleAiRate}
            title="Đổi nhịp độ giọng AI (Chậm 0.85x · Chuẩn 1x · Nhanh 1.15x)"
          >
            <Icon name="timer" size={16} />
            Nhịp AI: {AI_RATE_OPTIONS.find((o) => o.value === aiRate)?.label || "Chuẩn 1x"}
          </button>
          <button
            type="button"
            className={`st-audio-btn${aiVoiceOn ? " is-voice-on" : ""}`}
            onClick={toggleAiVoice}
            aria-pressed={aiVoiceOn}
          >
            <Icon name="audio" size={16} />
            {aiVoiceOn ? "Tự phát giọng AI: Bật" : "Tự phát giọng AI: Tắt"}
          </button>
          <button
            type="button"
            className={`st-audio-btn${aiMicListening ? " st-audio-btn--rec" : ""}`}
            onPointerDown={handleMicPointerDown}
            onPointerUp={handleMicPointerUp}
            disabled={aiAnswering}
            title="Bấm hoặc giữ mic để nói câu hỏi với AI, thả tay để AI trả lời ngay bằng giọng nói"
          >
            <Icon name={aiMicListening ? "stop" : "mic"} size={16} />
            {aiMicListening ? "Đang nghe… thả/bấm để gửi" : aiAnswering ? "AI đang trả lời…" : "Nói với AI"}
          </button>
        </div>
      </div>

      {/* BONG BÓNG TRẢ LỜI KHI NGƯỜI DÙNG HỎI AI BẰNG MIC — CÓ NÚT NGHE LẠI & DỪNG ĐỌC */}
      {aiBubble && (
        <div className="st-ai-reply" role="status" aria-live="polite">
          <img className="st-ai-reply__ava" src={xiangFace} alt="" />
          <div className="st-ai-reply__body">
            {aiBubble.question && <p className="st-ai-reply__q">Bạn hỏi: “{aiBubble.question}”</p>}
            {aiAnswering && <p className="st-note">Xiang đang suy nghĩ câu trả lời…</p>}
            {aiBubble.answer && (
              <>
                <p className="st-ai-reply__a">{aiBubble.answer}</p>
                <div className="st-ai-reply__acts">
                  <button
                    type="button"
                    className="st-audio-btn"
                    onClick={() => speakAi(aiBubble.answer, null, true)}
                  >
                    <Icon name="replay" size={14} /> Nghe lại AI nói
                  </button>
                  {aiSpeaking && (
                    <button type="button" className="st-audio-btn st-audio-btn--rec" onClick={stopAiSpeechNow}>
                      <Icon name="stop" size={14} /> Dừng nói
                    </button>
                  )}
                  {stage === "word" && word && (
                    <button
                      type="button"
                      className="st-audio-btn"
                      onClick={() => playSampleQuick(word.chu_han)}
                    >
                      <Icon name="audio" size={14} /> Nghe từ chuẩn ({word.chu_han})
                    </button>
                  )}
                </div>
              </>
            )}
            {aiBubble.error && <p className="st-fb st-fb--bad">{aiBubble.error}</p>}
          </div>
          <button
            type="button"
            className="st-chat__close"
            onClick={() => {
              cancelPendingAiAsk();
              stopAiSpeechNow();
              setAiBubble(null);
            }}
            aria-label="Đóng"
          >
            <Icon name="x" size={16} />
          </button>
        </div>
      )}

      {saveErr && <p className="st-fb st-fb--bad" role="alert">{saveErr}</p>}

      {/* 1. MỞ ĐẦU BÀI HỌC */}
      {stage === "intro" && (
        <article className="st-intro-card">
          <div className="st-intro-card__head">
            <span className="st-eyebrow">
              {data.ten_cap_do} · Bài {data.bai_so}/{data.tong_bai}
            </span>
            {isCompleted && (
              <span className="st-pill st-pill--done">
                <Icon name="check" size={12} /> Đã hoàn thành
              </span>
            )}
          </div>
          <h1>{data.ten}</h1>
          <div className="st-goal-box">
            <strong>
              <Icon name="target" size={18} /> Mục tiêu học tập
            </strong>
            <p>{data.muc_tieu || data.mo_ta}</p>
          </div>

          {!isCompleted ? (
            <div className="st-intro-acts">
              <button type="button" className="xc-btn" onClick={startLessonSequential}>
                <Icon name="play" size={18} /> Bắt đầu học
              </button>
            </div>
          ) : (
            <div className="st-review-choices">
              <div className="st-review-grid">
                <button type="button" className="st-review-opt" onClick={startLessonSequential}>
                  <span className="st-card-ico" aria-hidden="true">
                    <Icon name="play" size={20} />
                  </span>
                  <strong>Ôn theo tuần tự từ đầu</strong>
                  <span>Đi lại từng bước của cả bài giống như lúc học.</span>
                </button>
                <button type="button" className="st-review-opt" onClick={openReviewPicker}>
                  <span className="st-card-ico" aria-hidden="true">
                    <Icon name="layers" size={20} />
                  </span>
                  <strong>Chọn thẳng từ cần ôn</strong>
                  <span>Mở danh sách nội dung bài và bấm thẳng vào từ muốn xem.</span>
                </button>
              </div>
            </div>
          )}
        </article>
      )}

      {/* 2. CHỌN THẲNG TỪ KHI ÔN LẠI */}
      {stage === "picker" && (
        <article className="st-panel">
          <div className="st-panel__head">
            <h2>Chọn phần hoặc từ cần ôn</h2>
            <button type="button" className="xc-btn xc-btn--plain xc-btn--sm" onClick={startLessonSequential}>
              Ôn tuần tự từ đầu
            </button>
          </div>
          <ul className="st-picker-list">
            <li>
              <button
                type="button"
                className="st-picker-item"
                onClick={() => {
                  stopAiSpeechNow();
                  setStage("knowledge");
                }}
              >
                <span className="st-card-ico" aria-hidden="true"><Icon name="doc" size={18} /></span>
                <div className="st-picker-item__info">
                  <strong>Giải thích kiến thức</strong>
                  <span>{data.ten}</span>
                </div>
                <Icon name="arrow" size={16} />
              </button>
            </li>
            {words.map((w, idx) => (
              <li key={`${w.chu_han}-${idx}`}>
                <button type="button" className="st-picker-item" onClick={() => goToWord(idx, 1)}>
                  <span className="st-picker-item__han" lang="zh">{w.chu_han}</span>
                  <div className="st-picker-item__info">
                    <strong>Từ {idx + 1}: {w.pinyin}</strong>
                    <span>{w.nghia}</span>
                  </div>
                  <Icon name="arrow" size={16} />
                </button>
              </li>
            ))}
          </ul>
        </article>
      )}

      {/* 3. GIẢI THÍCH KIẾN THỨC (ĐỌC NHANH TRƯỚC KHI VÀO TỪ ĐẦU TIÊN) */}
      {stage === "knowledge" && (
        <article className="st-focus-card">
          <span className="st-eyebrow">Kiến thức bài học</span>
          <h2>{data.ten}</h2>
          <ul className="st-notes">
            {(data.giai_thich || []).map((line) => (
              <li key={line}>{line}</li>
            ))}
          </ul>
          <footer className="st-stage-foot">
            {studyFlow === "pick" && (
              <button type="button" className="xc-btn xc-btn--plain" onClick={openReviewPicker}>
                <Icon name="arrowLeft" size={16} /> Chọn mục khác
              </button>
            )}
            {totalWords > 0 && (
              <button type="button" className="xc-btn" onClick={() => goToWord(0, 1)}>
                Bắt đầu Từ 1/{totalWords} <Icon name="arrow" size={16} />
              </button>
            )}
          </footer>
        </article>
      )}

      {/* 4. HỌC TỪNG TỪ — 4 BƯỚC: NGHE · ĐỌC CÂU · CÁCH VIẾT · NÓI */}
      {stage === "word" && word && (
        <article className="st-focus-card">
          <div className="st-focus-head">
            <span className="st-eyebrow">
              Từ {wordIdx + 1} / {totalWords}
            </span>
            <ol className="st-step-dots" aria-label="4 bước của từ hiện tại">
              {STEP_LABELS.map((lbl, idx) => {
                const n = idx + 1;
                const cls = n === subStep ? " is-now" : n < subStep ? " is-done" : "";
                return (
                  <li key={lbl} className={`st-step-dot${cls}`}>
                    {lbl}
                  </li>
                );
              })}
            </ol>
          </div>

          {/* BƯỚC 1: NGHE PHÁT ÂM — HIỆN RÕ NHÃN CHỮ HÁN / PINYIN / NGHĨA */}
          {subStep === 1 && (
            <div className="st-step-body">
              <h2 className="st-step-title">Bước 1: Nghe phát âm</h2>
              <p className="st-step-guide">
                Nghe bao nhiêu lần cũng được. Nhìn kỹ từng phần bên dưới để nhớ mặt chữ, cách đọc và nghĩa nhé!
              </p>
              <div className="st-word-facts" aria-label="Thông tin chữ Hán, Pinyin và nghĩa">
                <div className="st-word-fact">
                  <span className="st-word-fact__lbl">Đây là chữ Hán:</span>
                  <span className="st-han st-han--xl" lang="zh">{word.chu_han}</span>
                </div>
                <div className="st-word-fact">
                  <span className="st-word-fact__lbl">Đây là Pinyin:</span>
                  <span className="st-py st-py--lg">{word.pinyin}</span>
                </div>
                {showAmBoi && word.am_boi && (
                  <div className="st-word-fact">
                    <span className="st-word-fact__lbl">Giống tiếng Việt:</span>
                    <strong className="st-amboi-chip">≈ «{word.am_boi}»</strong>
                  </div>
                )}
                <div className="st-word-fact">
                  <span className="st-word-fact__lbl">Đây là nghĩa tiếng Việt:</span>
                  <strong className="st-mean st-mean--lg">{word.nghia}</strong>
                </div>
              </div>
              {showAmBoi && word.am_boi && (
                <p className="st-amboi-sub">
                  (Âm giống tiếng Việt «{word.am_boi}» chỉ để gợi nhớ nhanh, hãy nghe và bắt chước giọng chuẩn tiếng Trung)
                </p>
              )}
              {word.bien_dieu?.map((note) => (
                <div key={note} className="st-sandhi">{note}</div>
              ))}
              <p className="st-step-notice">
                Bạn nghe và nhớ tất cả rồi thì mới bấm vào nút <b>Đã nghe rõ và nhớ rồi → Tiếp tục</b> nhé!
              </p>
              <div className="st-step-center-acts">
                <button
                  type="button"
                  className={wp.da_nghe ? "xc-btn xc-btn--plain" : "xc-btn"}
                  onClick={() => handleStep1Listen(word)}
                >
                  <Icon name="audio" size={18} /> {playingSample ? "Đang phát…" : "Nghe lại"}
                </button>
                <button
                  type="button"
                  className="xc-btn"
                  disabled={!step1CanNext}
                  onClick={() => goToSubStep(2, word)}
                >
                  <Icon name="check" size={16} /> Đã nghe rõ và nhớ rồi → Tiếp tục
                </button>
              </div>
              {!wp.da_nghe && studyFlow !== "pick" && (
                <p className="st-note">
                  {playingSample ? "Đang phát giọng mẫu, nghe hết âm rồi bấm nhớ nhé…" : "Bấm Nghe lại để nghe phát âm chuẩn trước khi chuyển bước nhé."}
                </p>
              )}
              <label className="st-toggle">
                <input type="checkbox" checked={showAmBoi} onChange={(e) => setShowAmBoi(e.target.checked)} />
                <span>Hiện đọc gợi nhớ tiếng Việt</span>
              </label>
            </div>
          )}

          {/* BƯỚC 2: NGHE VÀ ĐỌC CÂU VÍ DỤ */}
          {subStep === 2 && (
            <div className="st-step-body">
              <h2 className="st-step-title">Bước 2: Nghe và đọc câu ví dụ</h2>
              <p className="st-step-guide">
                Nghe trọn câu mẫu và đọc theo thoải mái. Nhìn kỹ từng phần bên dưới để nhớ chữ Hán, Pinyin và nghĩa của cả câu nhé!
              </p>
              <div className="st-word-facts" aria-label="Thông tin câu tiếng Trung, Pinyin và nghĩa">
                <div className="st-word-fact">
                  <span className="st-word-fact__lbl">Đây là câu tiếng Trung:</span>
                  <span className="st-han st-han--lg" lang="zh">{word.vd_cau || word.chu_han}</span>
                </div>
                <div className="st-word-fact">
                  <span className="st-word-fact__lbl">Đây là Pinyin:</span>
                  <span className="st-py st-py--lg">{word.vd_pinyin || word.pinyin}</span>
                </div>
                {showAmBoi && (word.vd_am_boi || word.am_boi) && (
                  <div className="st-word-fact">
                    <span className="st-word-fact__lbl">Giống tiếng Việt:</span>
                    <strong className="st-amboi-chip">≈ «{word.vd_am_boi || word.am_boi}»</strong>
                  </div>
                )}
                <div className="st-word-fact">
                  <span className="st-word-fact__lbl">Đây là nghĩa tiếng Việt:</span>
                  <strong className="st-mean st-mean--lg">{word.vd_nghia || word.nghia}</strong>
                </div>
              </div>
              <div className="st-mnemonic st-mnemonic--rich">
                <div className="st-mnemonic__head st-mnemonic__head--split">
                  <span className="st-mnemonic__title">
                    <Icon name="spark" size={16} />
                    <strong>Phân tích câu mẫu:</strong>
                  </span>
                  <button
                    type="button"
                    className="st-audio-btn"
                    onClick={() => speakAi(buildStep2SpeechText(word, step2Details), null, true)}
                  >
                    <Icon name="audio" size={14} /> Nghe AI giảng
                  </button>
                </div>
                <ul className="st-mnemonic__parts">
                  {step2Details.map((part, idx) => (
                    <li key={`${part.nhan}-${part.chu}-${idx}`} className="st-mnemonic__part">
                      <span className="st-mnemonic__tag">{part.nhan}</span>
                      <span className="st-han st-mnemonic__han" lang="zh">{part.chu}</span>
                      {part.pinyin && <span className="st-mnemonic__py">({part.pinyin})</span>}
                      {showAmBoi && part.am_boi && <span className="st-amboi-chip">≈ «{part.am_boi}»</span>}
                      {part.nghia && <span className="st-mnemonic__meaning">= {part.nghia}</span>}
                      {part.chu && (
                        <button
                          type="button"
                          className="st-audio-btn st-mnemonic__play"
                          aria-label={`Nghe phát âm ${part.chu}`}
                          onClick={() => playSampleQuick(part.chu)}
                        >
                          <Icon name="audio" size={14} /> Nghe
                        </button>
                      )}
                    </li>
                  ))}
                </ul>
                <p className="st-mnemonic__sum">
                  <b>Nối lại:</b> {word.vd_cau || word.chu_han} ({word.vd_pinyin || word.pinyin})
                  {showAmBoi && (word.vd_am_boi || word.am_boi) && ` ≈ «${word.vd_am_boi || word.am_boi}»`} = {word.vd_nghia || word.nghia}
                </p>
              </div>
              {!wp.da_doc && studyFlow !== "pick" && (
                <p className="st-note">
                  {playingSample ? "Đang phát câu mẫu, nghe hết câu rồi đi tiếp nhé…" : "Bấm Nghe lại câu để nghe câu mẫu trước khi tiếp tục nhé."}
                </p>
              )}
              <p className="st-step-notice">
                Bạn nghe và hiểu câu mẫu, Pinyin và nghĩa rồi thì mới bấm vào nút <b>Đã hiểu nghĩa → Tiếp tục</b> nhé!
              </p>
              <div className="st-step-center-acts">
                <button
                  type="button"
                  className={wp.da_doc ? "xc-btn xc-btn--plain" : "xc-btn"}
                  onClick={() => handleStep2ListenSentence(word)}
                >
                  <Icon name="audio" size={18} /> {playingSample ? "Đang phát…" : "Nghe lại câu"}
                </button>
                <button
                  type="button"
                  className="xc-btn"
                  disabled={!step2CanNext}
                  onClick={() => goToSubStep(3, word)}
                >
                  <Icon name="check" size={16} /> Đã hiểu nghĩa → Tiếp tục
                </button>
              </div>
              <label className="st-toggle">
                <input type="checkbox" checked={showAmBoi} onChange={(e) => setShowAmBoi(e.target.checked)} />
                <span>Hiện đọc gợi nhớ tiếng Việt</span>
              </label>
            </div>
          )}

          {/* BƯỚC 3: NHẬN BIẾT MẶT CHỮ & CÁCH VIẾT */}
          {subStep === 3 && (
            <div className="st-step-body">
              <h2 className="st-step-title">Bước 3: Nhận biết mặt chữ & cách viết</h2>
              <p className="st-step-guide">
                Nhìn kỹ vài giây rồi tự che chữ đi, thử tưởng tượng xem chữ viết như thế nào nhé!
              </p>
              <div className="st-single-line">
                {!hideWriteChar ? (
                  <div className="st-write-box" aria-label="Ô chữ mẫu hướng dẫn viết">
                    <span
                      key={`${word.chu_han}-${writeReplay}`}
                      className={`st-han st-han--xl st-write-box__char${writeReplay > 0 ? " is-replaying" : ""}`}
                      lang="zh"
                    >
                      {word.chu_han}
                    </span>
                  </div>
                ) : (
                  <div className="st-blind-pad" aria-label="Đang che chữ để bạn tự tưởng tượng nét viết">
                    <span>Thử nhẩm lại hình dáng chữ «{word.pinyin}» trong đầu…</span>
                  </div>
                )}
                <p className="st-mean-row">
                  <strong className="st-py st-py--lg">{word.pinyin}</strong> —{" "}
                  <strong className="st-mean">{word.nghia}</strong>
                </p>
                {showAmBoi && word.am_boi && (
                  <span className="st-amboi-chip">Giống tiếng Việt: ≈ «{word.am_boi}»</span>
                )}
                <button
                  type="button"
                  className="st-audio-btn"
                  onClick={() => setHideWriteChar((v) => !v)}
                >
                  <Icon name="layers" size={14} /> {hideWriteChar ? "Hiện mặt chữ" : "Che chữ để tự nhẩm"}
                </button>
              </div>
              <div className="st-mnemonic st-mnemonic--rich">
                <div className="st-mnemonic__head st-mnemonic__head--split">
                  {(word.meo_nho_chi_tiet || word.meo_nho_chu) ? (
                    <span className="st-mnemonic__title">
                      <Icon name="spark" size={16} />
                      <strong>Chữ này giống như:</strong>
                    </span>
                  ) : (
                    <span className="st-mnemonic__title">
                      <Icon name="doc" size={16} />
                      <strong>Ghi nhớ mặt chữ & cách viết:</strong>
                    </span>
                  )}
                  <button
                    type="button"
                    className="st-audio-btn"
                    onClick={() => speakAi(buildStep3SpeechText(word, wordIdx), null, true)}
                  >
                    <Icon name="audio" size={14} /> Nghe AI đọc
                  </button>
                </div>
                {(word.meo_nho_chi_tiet || word.meo_nho_chu) && (
                  <>
                    {word.meo_nho_chi_tiet?.cac_phan?.length > 0 ? (
                      <ul className="st-mnemonic__parts">
                        {word.meo_nho_chi_tiet.cac_phan.map((part) => (
                          <li key={`${part.nhan}-${part.chu}`} className="st-mnemonic__part">
                            <span className="st-mnemonic__tag">{part.nhan}</span>
                            <span className="st-han st-mnemonic__han" lang="zh">{part.chu}</span>
                            {part.pinyin && <span className="st-mnemonic__py">({part.pinyin})</span>}
                            {showAmBoi && part.am_boi && <span className="st-amboi-chip">≈ «{part.am_boi}»</span>}
                            <span className="st-mnemonic__meaning">= {part.y_nghia}</span>
                          </li>
                        ))}
                      </ul>
                    ) : (
                      <p>{word.meo_nho_chu}</p>
                    )}
                    {word.meo_nho_chi_tiet?.ket_hop && (
                      <p className="st-mnemonic__sum">
                        <b>Kết hợp lại:</b> {word.meo_nho_chi_tiet.ket_hop}
                      </p>
                    )}
                  </>
                )}
                <div
                  className={
                    `${word.meo_nho_chi_tiet || word.meo_nho_chu ? "st-mnemonic__write" : "st-mnemonic__write st-mnemonic__write--bare"}`
                    + `${writeReplay > 0 ? " is-replaying" : ""}`
                  }
                >
                  <Icon name="doc" size={16} />
                  <div>
                    <p>
                      <b>Cách viết:</b> {word.cach_viet || word.meo_nho_chu}
                    </p>
                    <p className="st-note">
                      Nhìn kỹ cấu tạo từng phần rồi thử che chữ để tự tưởng tượng lại nét viết nha.
                    </p>
                  </div>
                </div>
              </div>
              <div className="st-step-center-acts">
                <button
                  type="button"
                  className="xc-btn xc-btn--plain"
                  onClick={() => {
                    setHideWriteChar(false);
                    setWriteReplay((n) => n + 1);
                    updateCurrentWordProgress(word.chu_han, { da_viet: true });
                  }}
                >
                  <Icon name="replay" size={18} /> Xem lại cách viết
                </button>
                <button
                  type="button"
                  className="xc-btn"
                  onClick={() => {
                    updateCurrentWordProgress(word.chu_han, { da_viet: true });
                    goToSubStep(4, word);
                  }}
                >
                  <Icon name="check" size={16} /> Đã nhớ mặt chữ → Tiếp tục
                </button>
              </div>
            </div>
          )}

          {/* BƯỚC 4: THỰC HÀNH NÓI */}
          {subStep === 4 && (
            <div className="st-step-body">
              <h2 className="st-step-title">Bước 4: Thực hành nói</h2>
              <p className="st-step-guide">Bấm ghi âm, nói theo mẫu, rồi nghe lại chính bạn nhé!</p>
              <div className="st-single-line">
                <span className="st-han st-han--xl" lang="zh">{word.chu_han}</span>
                <p className="st-mean-row">
                  <strong className="st-py st-py--lg">{word.pinyin}</strong>
                  {step4ToneDesc ? ` — ${step4ToneDesc}` : ""}
                </p>
              </div>
              {showAmBoi && word.am_boi && (
                <p className="st-amboi-sub">
                  (Gợi nhớ: “{word.am_boi}” — chỉ để tham khảo, hãy nghe và đọc theo phát âm chuẩn tiếng Trung)
                </p>
              )}

              {word.video_khau_hinh ? (
                <div className="st-mouth-box">
                  <video
                    key={word.video_khau_hinh}
                    ref={mouthVideoRef}
                    className="st-mouth-video"
                    src={mediaUrl(word.video_khau_hinh)}
                    autoPlay
                    loop
                    muted
                    playsInline
                    preload="metadata"
                    onLoadedMetadata={(e) => {
                      e.currentTarget.playbackRate = slowMouth ? 0.6 : 1;
                    }}
                  />
                  <div className="st-mouth-ctrls">
                    <button
                      type="button"
                      className={`st-audio-btn${slowMouth ? " is-voice-on" : ""}`}
                      onClick={() => {
                        const next = !slowMouth;
                        setSlowMouth(next);
                        if (mouthVideoRef.current) mouthVideoRef.current.playbackRate = next ? 0.6 : 1;
                      }}
                    >
                      <Icon name="timer" size={14} /> {slowMouth ? "Tốc độ: Chậm 0.6x" : "Xem chậm 0.6x"}
                    </button>
                    <button
                      type="button"
                      className="st-audio-btn"
                      onClick={() => {
                        const v = mouthVideoRef.current;
                        if (!v) return;
                        if (v.paused) {
                          v.play().catch(() => {});
                          setMouthPaused(false);
                        } else {
                          v.pause();
                          setMouthPaused(true);
                        }
                      }}
                    >
                      <Icon name={mouthPaused ? "play" : "stop"} size={14} /> {mouthPaused ? "Phát tiếp" : "Tạm dừng"}
                    </button>
                  </div>
                </div>
              ) : (
                <PronunciationVisual guide={word.huong_dan_phat_am} />
              )}

              {step4MouthDesc && (
                <div className="st-mnemonic">
                  <Icon name="audio" size={16} />
                  <p>
                    <b>Khẩu hình:</b> {step4MouthDesc}
                  </p>
                </div>
              )}

              <div className="st-step-center-acts">
                <button
                  type="button"
                  className="xc-btn xc-btn--plain"
                  onClick={() => playSampleQuick(word.chu_han)}
                >
                  <Icon name="audio" size={18} /> Nghe mẫu
                </button>
                {!recordingSpeak ? (
                  <button type="button" className="xc-btn" onClick={() => startStep4Record(word)}>
                    <Icon name="mic" size={18} /> {recUrl ? "Ghi âm lại" : "Ghi âm"}
                  </button>
                ) : (
                  <button type="button" className="st-audio-btn st-audio-btn--rec" onClick={stopStep4Record}>
                    <Icon name="stop" size={18} /> Dừng ghi âm
                  </button>
                )}
                {recUrl && !recordingSpeak && (
                  <button
                    type="button"
                    className="xc-btn xc-btn--plain"
                    onClick={() => {
                      stopAiAndSampleOnly();
                      const el = recPlayRef.current;
                      if (!el) return;
                      el.currentTime = 0;
                      el.play().catch(() => {});
                    }}
                  >
                    <Icon name="play" size={18} /> Nghe lại bản ghi
                  </button>
                )}
              </div>

              {recordingSpeak && (
                <div className="st-rec-status" role="status">
                  <span className="st-rec-dot" aria-hidden="true" />
                  <span>Đang ghi âm & lắng nghe…</span>
                </div>
              )}

              {recUrl && (
                <div className="st-playback">
                  <span className="st-note">Nghe lại giọng bạn:</span>
                  <audio
                    ref={recPlayRef}
                    className="st-speak-audio"
                    controls
                    src={recUrl}
                    onPlay={stopAiAndSampleOnly}
                    aria-label="Bản ghi âm của bạn"
                  />
                </div>
              )}

              {checkingSpeak && <p className="st-note">AI đang nghe bản ghi âm và phân tích thanh điệu…</p>}
              {speakFeedback && (
                <div
                  className={`st-fb ${
                    speakFeedback.muc === "tot"
                      ? "st-fb--ok"
                      : speakFeedback.muc === "thu_lai"
                        ? "st-fb--bad"
                        : "st-fb--warn"
                  }`}
                >
                  <p>{speakFeedback.nhan_xet}</p>
                  {speakFeedback.nghe_duoc && (
                    <p className="st-fb__tip">
                      <b>AI nghe được từ bản ghi:</b> “{speakFeedback.nghe_duoc}”
                    </p>
                  )}
                  {speakFeedback.diem_tot && (
                    <p className="st-fb__tip">
                      <b>Điểm tốt:</b> {speakFeedback.diem_tot}
                    </p>
                  )}
                  {speakFeedback.can_cai_thien && (
                    <p className="st-fb__tip">
                      <b>Cần cải thiện:</b> {speakFeedback.can_cai_thien}
                    </p>
                  )}
                  {speakFeedback.goi_y && <p className="st-fb__tip">{speakFeedback.goi_y}</p>}
                  {(lastSpeakRef.current || aiSpeaking) && (
                    <div className="st-ai-reply__acts">
                      {lastSpeakRef.current && (
                        <button
                          type="button"
                          className="st-audio-btn"
                          disabled={checkingSpeak}
                          onClick={() => {
                            unlockAudioPlayback();
                            analyzeWavSpeakingPayload(lastSpeakRef.current);
                          }}
                        >
                          <Icon name="spark" size={14} /> Phân tích lại bản ghi này
                        </button>
                      )}
                      {aiSpeaking && (
                        <button type="button" className="st-audio-btn st-audio-btn--rec" onClick={stopAiSpeechNow}>
                          <Icon name="stop" size={14} /> Dừng nói
                        </button>
                      )}
                    </div>
                  )}
                </div>
              )}
              {recErr && <p className="st-note" role="alert">{recErr}</p>}

              <div className="st-step-next-row">
                {studyFlow === "pick" ? (
                  <button type="button" className="xc-btn" onClick={openReviewPicker}>
                    Chọn từ khác để ôn
                  </button>
                ) : (
                  <button
                    type="button"
                    className="xc-btn"
                    disabled={savingDone || !step4CanNext}
                    onClick={() => {
                      if (!isLastWord) celebrateAndAdvance(word, wordIdx);
                      else finishWholeLesson();
                    }}
                  >
                    {savingDone
                      ? "Đang lưu hoàn thành…"
                      : isLastWord
                        ? "Hoàn thành bài học"
                        : speakFeedback?.muc === "tot"
                          ? "Tuyệt vời! Sang từ tiếp theo →"
                          : "Sang từ tiếp theo →"}
                    {savingDone || !isLastWord ? null : <Icon name="check" size={16} />}
                  </button>
                )}
              </div>
              {!step4CanNext && studyFlow !== "pick" && (
                <p className="st-note">Mình thử bấm Ghi âm và nói theo mẫu nhé, đừng ngại nha!</p>
              )}
            </div>
          )}

          {studyFlow === "pick" && (
            <footer className="st-stage-foot">
              <button type="button" className="xc-btn xc-btn--plain xc-btn--sm" onClick={openReviewPicker}>
                <Icon name="arrowLeft" size={14} /> Chọn từ khác
              </button>
            </footer>
          )}
        </article>
      )}

      {/* 4B. KHUNG KHÍCH LỆ SAU KHI BẤM "TUYỆT VỜI! SANG TỪ TIẾP THEO" */}
      {stage === "celebrate" && word && (
        <article className="st-focus-card st-celebrate-stage" aria-live="polite">
          <div className="st-victory-card" role="status">
            <div className="st-victory-card__top">
              <span className="st-victory-card__ico">
                <Icon name="award" size={24} />
              </span>
              <div className="st-victory-card__meta">
                <strong className="st-victory-card__title">
                  TUYỆT VỜI! Chinh phục xong Từ {wordIdx + 1}/{totalWords}
                </strong>
                <span className="st-victory-card__word">
                  {word.chu_han} ({word.pinyin}) — {word.nghia}
                </span>
              </div>
            </div>
            <p className="st-victory-card__msg">
              {pickFlowLine(PRAISE_POOL, word, wordIdx, totalWords)}
            </p>
          </div>
          <div className="st-step-center-acts">
            <button type="button" className="xc-btn" onClick={() => goToWord(wordIdx + 1, 1)}>
              Sang Từ {wordIdx + 2}/{totalWords} ngay <Icon name="arrow" size={16} />
            </button>
          </div>
        </article>
      )}

      {/* 5. HOÀN THÀNH HẾT BÀI */}
      {stage === "done" && (
        <article className={`st-done-card${doneResult?.cap_moi_mo ? " st-done-card--levelup" : ""}`}>
          <span className="st-modal__badge" aria-hidden="true">
            <Icon name={doneResult?.cap_moi_mo ? "award" : "check"} size={34} />
          </span>
          {doneResult?.cap_moi_mo ? (
            <>
              <span className="st-eyebrow">Mở khóa cấp độ mới</span>
              <h1>Chúc mừng! Bạn đã mở khóa {doneResult.cap_moi_mo.ten}</h1>
            </>
          ) : (
            <>
              <span className="st-eyebrow">Hoàn thành bài học</span>
              <h1>Chúc mừng bạn! Hoàn thành Bài {data.bai_so} rồi đấy</h1>
            </>
          )}
          {doneResult?.nang_luong_cong > 0 && (
            <span className="st-pill st-pill--done">
              <Icon name="sprout" size={14} /> +{doneResult.nang_luong_cong} năng lượng ({doneResult.nang_luong}/{doneResult.nang_luong_toi_da})
            </span>
          )}
          <div className="st-done-card__acts">
            <button type="button" className="xc-btn xc-btn--plain" onClick={openReviewPicker}>
              Xem lại bài
            </button>
            {doneResult?.cap_moi_mo?.id ? (
              <Link className="xc-btn" to={`/hoc-vien/hoc-bai/cap/${doneResult.cap_moi_mo.id}`}>
                Vào học {doneResult.cap_moi_mo.ten} <Icon name="arrow" size={16} />
              </Link>
            ) : nextHref ? (
              <Link className="xc-btn" to={nextHref}>
                Bài tiếp theo <Icon name="arrow" size={16} />
              </Link>
            ) : null}
            <Link className="xc-btn xc-btn--plain" to={backToLevel}>
              Quay lại danh sách bài
            </Link>
          </div>
        </article>
      )}
    </section>
  );
}
