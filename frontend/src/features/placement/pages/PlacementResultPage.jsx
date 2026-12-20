/**
 * Màn hình Kết quả Khảo sát đầu vào đề cố định 11 câu.
 * Bố cục đúng 3 khối chính:
 *  1) Kết quả xếp cấp HSK, lý do được xếp cấp theo luật cố định và nút chính "Bắt đầu học".
 *  2) Số câu đúng theo từng cấp (HSK 1 – HSK 4) kèm ngưỡng đạt và nhận định tóm tắt.
 *  3) Kết quả chi tiết từng câu (Câu 1 – Câu 10): đề bài, câu trả lời, đáp án chuẩn và giải thích.
 */
import { useCallback, useEffect, useRef, useState } from "react";
import { Link, useParams, useSearchParams } from "react-router-dom";

import xiangFace from "../../../assets/images/xiang/home/xiang_face.webp";
import "../../../layouts/staffShell.css";
import HanziText from "../../../shared/components/HanziText.jsx";
import Icon from "../../../shared/components/Icon.jsx";
import { LATIN, SKILL } from "../../../shared/components/LessonParts.jsx";
import "../../../shared/styles/aiDiagnostic.css";
import "../../../shared/styles/catalog.css";
import { useTheme } from "../../../shared/hooks/useTheme.js";
import XiangChat from "../../ai_tutor/components/XiangChat.jsx";
import "../../ai_tutor/styles/xiangChat.css";
import { useAuth } from "../../auth/context/AuthContext.jsx";
import { skillSlug } from "../../practice/utils/skills.js";
import "../../home/styles/studentDashboard.css";
import "../../mock_test/styles/mockTest.css";
import { analyzePlacement, askPlacementXiang, getPlacementResult } from "../api/placementApi.js";
import "../styles/placement.css";

const INSIGHT_LABEL = {
  diem_manh: "Điểm mạnh",
  diem_yeu: "Cần ưu tiên củng cố",
  nhan_xet: "Nhận xét",
};

export default function PlacementResultPage() {
  const { luotId } = useParams();
  const [params] = useSearchParams();
  const { token } = useAuth();
  const [theme] = useTheme();

  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState("");
  const [reloadTick, setReloadTick] = useState(0);
  const [analyzing, setAnalyzing] = useState(false);
  const [error, setError] = useState("");
  const [focusSlot, setFocusSlot] = useState(null);
  const [filterMode, setFilterMode] = useState("all"); // all | strong | weak
  const scrollTimerRef = useRef(null);
  const pollTimerRef = useRef(null);
  const mountedRef = useRef(true);

  useEffect(() => {
    mountedRef.current = true;
    return () => {
      mountedRef.current = false;
      if (scrollTimerRef.current) clearTimeout(scrollTimerRef.current);
      if (pollTimerRef.current) clearTimeout(pollTimerRef.current);
    };
  }, []);

  const pollResult = useCallback(
    (attempt = 0) => {
      if (!mountedRef.current) return;
      if (attempt >= 30) {
        setError("Quá trình chấm và phân tích mất nhiều thời gian hơn dự kiến. Bạn bấm Thử lại nhé.");
        setAnalyzing(false);
        return;
      }
      pollTimerRef.current = setTimeout(async () => {
        try {
          const res = await getPlacementResult(token, luotId);
          if (!mountedRef.current) return;
          setData(res);
          if (res.trang_thai_phan_tich === "xong") {
            setAnalyzing(false);
            window.dispatchEvent(new Event("xianglingo:stats"));
            return;
          }
          if (res.trang_thai_phan_tich === "loi") {
            setAnalyzing(false);
            return;
          }
          pollResult(attempt + 1);
        } catch (err) {
          if (!mountedRef.current) return;
          setError(err?.message || "Quá trình phân tích tạm thời gián đoạn. Bạn bấm Thử lại nhé.");
          setAnalyzing(false);
        }
      }, 2500);
    },
    [token, luotId]
  );

  const runAnalyze = useCallback(async () => {
    if (pollTimerRef.current) {
      clearTimeout(pollTimerRef.current);
      pollTimerRef.current = null;
    }
    setAnalyzing(true);
    setError("");
    try {
      const res = await analyzePlacement(token, luotId);
      if (!mountedRef.current) return;
      setData(res);
      if (res.trang_thai_phan_tich === "dang") {
        pollResult(0);
        return;
      }
      if (res.trang_thai_phan_tich === "xong") {
        window.dispatchEvent(new Event("xianglingo:stats"));
      }
      setAnalyzing(false);
    } catch (err) {
      if (!mountedRef.current) return;
      setError(err?.message || "Quá trình phân tích tạm thời gián đoạn. Bạn bấm Thử lại nhé.");
      setAnalyzing(false);
    }
  }, [token, luotId, pollResult]);

  useEffect(() => {
    let active = true;
    const controller = new AbortController();
    if (pollTimerRef.current) {
      clearTimeout(pollTimerRef.current);
      pollTimerRef.current = null;
    }
    setLoading(true);
    setLoadError("");
    setError("");
    setData(null);
    setFilterMode("all");
    setFocusSlot(null);

    getPlacementResult(token, luotId, controller.signal)
      .then((res) => {
        if (!active) return;
        setData(res);
        setLoading(false);
        if (res.trang_thai_phan_tich === "chua") {
          runAnalyze();
        } else if (res.trang_thai_phan_tich === "dang") {
          setAnalyzing(true);
          pollResult(0);
        }
      })
      .catch((err) => {
        if (active && err?.name !== "AbortError") {
          setLoadError(err?.message || "Không tải được kết quả khảo sát đầu vào");
          setLoading(false);
        }
      });

    return () => {
      active = false;
      controller.abort();
      if (pollTimerRef.current) {
        clearTimeout(pollTimerRef.current);
        pollTimerRef.current = null;
      }
    };
  }, [token, luotId, reloadTick, runAnalyze, pollResult]);

  const jumpToEvidence = useCallback((slotNo) => {
    setFilterMode("all");
    setFocusSlot(slotNo);
    if (scrollTimerRef.current) clearTimeout(scrollTimerRef.current);
    scrollTimerRef.current = setTimeout(() => {
      document.getElementById(`plm-ev-${slotNo}`)?.scrollIntoView({ behavior: "smooth", block: "center" });
    }, 50);
  }, []);

  const requestedSlot = Number(params.get("cau"));
  const requestedSlotReady = !loading && data?.trang_thai_phan_tich === "xong"
    && (data.chi_tiet_11_cau || []).some((item) => item.thu_tu === requestedSlot);
  useEffect(() => {
    if (requestedSlotReady) jumpToEvidence(requestedSlot);
  }, [requestedSlot, requestedSlotReady, jumpToEvidence]);

  if (loadError && !data) {
    return (
      <div className="xg xc" data-theme={theme}>
        <div className="plm-res">
          <div className="plm-card plm-card--center">
            <h1>Không tải được kết quả khảo sát</h1>
            <p role="alert">{loadError}</p>
            <div className="plm-err-acts">
              <button type="button" className="xc-btn" onClick={() => setReloadTick((k) => k + 1)}>
                Thử tải lại
              </button>
            </div>
          </div>
        </div>
      </div>
    );
  }

  if (loading || !data || analyzing || data.trang_thai_phan_tich === "dang") {
    return (
      <div className="xg xc" data-theme={theme}>
        <div className="plm-res">
          <div className="plm-card plm-card--center" role="status">
            <h1>Đang tổng hợp kết quả khảo sát</h1>
            <p className="xc-muted">Câu trả lời của bạn đã được lưu.</p>
          </div>
          {error && (
            <div className="plm-card plm-card--center">
              <p role="alert">{error}</p>
              <div className="plm-err-acts">
                <button type="button" className="xc-btn" onClick={runAnalyze}>
                  Thử chấm lại
                </button>
              </div>
            </div>
          )}
        </div>
      </div>
    );
  }

  if (data.trang_thai_phan_tich === "loi") {
    return (
      <div className="xg xc" data-theme={theme}>
        <div className="plm-res">
          <div className="plm-card plm-card--center">
            <h1>Phân tích kết quả tạm thời gián đoạn</h1>
            <p className="xc-muted">
              Câu trả lời của đề chính 11 câu đã được lưu. Hãy bấm nút bên dưới để hoàn tất bước chấm điểm và xếp cấp.
            </p>
            {error && <p role="alert">{error}</p>}
            <div className="plm-err-acts">
              <button type="button" className="xc-btn" onClick={runAnalyze} disabled={analyzing}>
                Thử chấm lại ngay
              </button>
            </div>
          </div>
        </div>
      </div>
    );
  }

  const capDeXuat = data.phan_2_cap_de_xuat?.cap_do;
  const allLevels = data.muc_tieu_hien_tai?.danh_sach_cap || [];
  const levelStats = data.thong_ke_theo_cap || [];
  const allItems = data.chi_tiet_11_cau || [];
  const isBeginnerTrack = allItems.length === 0;
  const capOrder = capDeXuat?.thu_tu || 1;
  const reasonText = data.ly_do_xep_cap;
  const lockedJumpSkills = data.ky_nang_khoa_vuot || [];
  const openJumpSkills = data.ky_nang_mo_vuot || [];
  const retestDone = data.retest_da_lam || [];
  const insights = data.phan_1_nhan_dinh || [];
  const inLevelItems = allItems.filter((item) => item.cap_thu_tu === capOrder
    && (capOrder !== 1 || item.ky_nang !== "viet") && item.trang_thai_thao_tac !== "loi_ky_thuat");
  const reviewTopics = new Map();
  for (const item of inLevelItems) {
    const skipped = item.trang_thai_thao_tac === "bo_qua";
    if (!skipped && item.dung !== false) continue;
    const key = `${item.ky_nang}:${item.nhom_kien_thuc_id || item.nhom_kien_thuc || ""}`;
    const topic = reviewTopics.get(key) || {
      skill: item.ten_ky_nang,
      name: item.nhom_kien_thuc,
      wrong: 0,
      skipped: 0,
      items: [],
    };
    if (skipped) topic.skipped += 1;
    else topic.wrong += 1;
    topic.items.push(item.thu_tu);
    reviewTopics.set(key, topic);
  }
  const recommendedLessons = data.phan_3_bai_nen_hoc || [];

  const filteredItems = allItems.filter((c) => {
    if (filterMode === "weak") return c.trang_thai_thao_tac === "bo_qua" || c.dung === false;
    if (filterMode === "strong") return c.dung === true;
    return true;
  });

  return (
    <div className="xg xc" data-theme={theme}>
      <div className="plm-res plm-res--wide">
        {/* KHỐI 1: KẾT QUẢ XẾP LỚP, LÝ DO ĐƯỢC XẾP CẤP & NÚT BẮT ĐẦU HỌC */}
        <section className="sd-hero plm-section">
          <div className="sd-hero__top">
            <div className="sd-hero__intro">
              <span className="sd-hero__eyebrow">
                <Icon name="spark" size={14} />
                {isBeginnerTrack
                  ? "Bỏ qua khảo sát · Lộ trình khởi đầu"
                  : "Kết quả khảo sát đầu vào"}
              </span>
              <h1>{`Bắt đầu Ôn luyện ${capDeXuat?.ten || "HSK 1"}`}</h1>
              {reasonText && (
                <div className="plm-reason-box">
                  <span className="plm-reason-box__label">Lý do được xếp cấp</span>
                  <p className="plm-hero-sub">{reasonText}</p>
                </div>
              )}
            </div>
            <img className="sd-hero__masc" src={xiangFace} alt="" />
          </div>

          {allLevels.length > 0 && (
            <div className="sd-level-bar" role="list" aria-label="Trạng thái mở khóa 4 cấp HSK">
              {allLevels.map((lv) => {
                const isCurrent = lv.thu_tu === capOrder;
                const isUnlocked = lv.thu_tu <= capOrder;
                const cls = isCurrent ? " is-current" : isUnlocked ? " is-unlocked" : " is-locked";
                return (
                  <span key={lv.id} role="listitem" className={`sd-lv-pill${cls}`}>
                    <b>{lv.ten}</b>
                    <small className="plm-lv-status">
                      {isCurrent ? (
                        <>
                          <Icon name="spark" size={12} /> Cấp bắt đầu
                        </>
                      ) : isUnlocked ? (
                        <>
                          <Icon name="check" size={12} /> Đã mở khóa
                        </>
                      ) : (
                        <>
                          <Icon name="lock" size={12} /> Đang khóa
                        </>
                      )}
                    </small>
                  </span>
                );
              })}
            </div>
          )}

          {data.ghi_chu_gioi_han && <p className="plm-hero-sub">Lưu ý: {data.ghi_chu_gioi_han}</p>}
          {data.bo_qua_cap_cao && (
            <p className="plm-hero-sub">Mẹo: Bạn có thể bỏ qua câu ở cấp chưa học. Hệ thống dùng kết quả khảo sát để chọn lộ trình phù hợp.</p>
          )}
          <div className="plm-hero-acts">
            <Link className="sd-cta" to="/hoc-vien/on-luyen">
              Vào Ôn luyện <Icon name="arrow" size={16} />
            </Link>
            <Link className="xc-btn xc-btn--plain" to="/hoc-vien/tai-lieu">Xem tài liệu tra cứu</Link>
          </div>
        </section>

        {error && <p role="alert">{error}</p>}

        {/* KHỐI 2: SỐ CÂU ĐÚNG THEO TỪNG CẤP HSK 1–4 & NHẬN ĐỊNH TÓM TẮT */}
        {(levelStats.length > 0 || insights.length > 0) && (
          <section className="sd-section-card plm-section">
            <div className="sd-section-head">
              <div className="sd-section-head__title">
                <Icon name="chart" size={18} />
                <h2>Số câu đúng theo từng cấp</h2>
              </div>
            </div>

            {levelStats.length > 0 && (
              <div className="plm-level-grid" role="list" aria-label="Số câu đúng theo từng cấp HSK">
                {levelStats.map((lv) => {
                  const totalDots = Math.max(1, lv.tong || 0);
                  const locked = lv.thu_tu > capOrder;
                  const passed = !locked && lv.dat_nguong;
                  const retest = retestDone.find((rt) => rt.cap_thu_tu === lv.thu_tu);
                  return (
                    <div
                      key={lv.thu_tu}
                      role="listitem"
                      className={`plm-level-card${passed ? " plm-level-card--pass" : ""}`}
                    >
                      <div className="plm-level-card__head">
                        <strong className="plm-level-card__title">{lv.ten_cap}</strong>
                        <span className="plm-level-card__score">
                          Đề chính: {lv.dung}/{lv.tong} câu đúng
                        </span>
                      </div>

                      <div className="plm-level-dots" aria-hidden="true">
                        {Array.from({ length: totalDots }, (_, idx) => (
                          <span
                            key={idx}
                            className={`plm-level-dot${idx < lv.dung ? " is-right" : ""}`}
                          />
                        ))}
                      </div>

                      <div className="plm-level-card__foot">
                        {retest?.dat ? (
                          <span className="plm-level-card__status">
                            <Icon name="check" size={12} /> Đạt qua Retest: {retest.dung}/{retest.tong}
                          </span>
                        ) : (
                          <span className="plm-level-card__status">
                            <Icon name={locked ? "lock" : passed ? "check" : "spark"} size={12} />
                            {locked ? "Chưa mở khóa" : passed ? "Đạt yêu cầu cấp này" : lv.thu_tu === capOrder ? "Cấp bắt đầu" : "Đã mở khóa"}
                          </span>
                        )}
                        {retest && !retest.dat && <span>Retest chưa đạt: {retest.dung}/{retest.tong}</span>}
                      </div>
                    </div>
                  );
                })}
              </div>
            )}

            {retestDone.length > 0 && (
              <div className="plm-insights--sub">
                <h3 className="plm-review-heading">Kiểm tra xác nhận nền (Adaptive Retest)</h3>
                <ul className="plm-insights">
                  {retestDone.map((rt) => (
                    <li key={rt.cap_thu_tu} className={`plm-insight plm-insight--${rt.dat ? "diem_manh" : "diem_yeu"}`}>
                      <b>HSK {rt.cap_thu_tu} · {rt.dung}/{rt.tong} câu ({rt.dat ? "Đạt ≥ 3/4" : "Chưa đạt ≤ 2/4"})</b>
                      <p className="plm-insight__text">
                        {rt.dat
                          ? "Xác nhận sơ suất gõ nhầm ở câu đầu, đủ điều kiện tiếp tục lên cấp mục tiêu."
                          : `Chốt cứng trình độ tại HSK ${rt.cap_thu_tu} và khóa nút Vượt 10/10 để củng cố kiến thức nền.`}
                      </p>
                    </li>
                  ))}
                </ul>
              </div>
            )}

            {(openJumpSkills.length > 0 || lockedJumpSkills.length > 0) && (
              <div className="plm-insights--sub">
                <h3 className="plm-review-heading">Quyền Vượt chủ đề 10/10 khi bắt đầu {capDeXuat?.ten || "HSK 1"}</h3>
                <div className="plm-jump-grid">
                  {openJumpSkills.map((sk) => (
                    <span key={sk} className="plm-qbadge plm-qbadge--right">
                      <Icon name="check" size={12} /> {SKILL[sk] || sk}: Mở Vượt 10/10
                    </span>
                  ))}
                  {lockedJumpSkills.map((sk) => (
                    <span key={sk} className="plm-qbadge plm-qbadge--wrong">
                      <Icon name="lock" size={12} /> {SKILL[sk] || sk}: Mở Vượt sau khi đạt tất cả bài trong Chủ đề 1
                    </span>
                  ))}
                </div>
              </div>
            )}

            {insights.length > 0 && (
              <ul className={`plm-insights${levelStats.length > 0 ? " plm-insights--sub" : ""}`}>
                {insights.map((ins) => (
                  <li key={ins.thu_tu} className={`plm-insight plm-insight--${ins.loai}`}>
                    <div>
                      <b>
                        {INSIGHT_LABEL[ins.loai] || "Nhận xét"}
                        {ins.ky_nang ? ` · ${SKILL[ins.ky_nang] || ins.ky_nang}` : ""}
                        {ins.ten_nhom ? ` (${ins.ten_nhom})` : ""}
                      </b>
                      <p className="plm-insight__text">{ins.noi_dung}</p>
                    </div>
                    {ins.bang_chung?.length > 0 && (
                      <div className="plm-chips">
                        {ins.bang_chung.map((cNo) => (
                          <button key={cNo} type="button" className="plm-chip" onClick={() => jumpToEvidence(cNo)}>
                            Xem câu {cNo}
                          </button>
                        ))}
                      </div>
                    )}
                  </li>
                ))}
              </ul>
            )}

            {!isBeginnerTrack && (
              <div className="plm-insights--sub">
                <h3 className="plm-review-heading">Điểm cần củng cố và ôn tập</h3>
                {reviewTopics.size > 0 ? (
                  <ul className="plm-insights">
                    {[...reviewTopics].map(([key, topic]) => (
                      <li key={key} className="plm-insight plm-insight--diem_yeu">
                        <b>{topic.skill}{topic.name ? ` · ${topic.name}` : ""}</b>
                        <p className="plm-insight__text">
                          {[topic.wrong && `${topic.wrong} câu sai`, topic.skipped && `${topic.skipped} câu bỏ qua`]
                            .filter(Boolean).join(" · ")}
                        </p>
                        <div className="plm-chips">
                          {topic.items.map((number) => (
                            <button key={number} type="button" className="plm-chip" onClick={() => jumpToEvidence(number)}>
                              Xem lời giải câu {number}
                            </button>
                          ))}
                        </div>
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="xc-muted">{capOrder === 1 && data.dat_het_cau_trong_cap && openJumpSkills.length === 3
                    ? "Bạn đã làm đúng cả hai câu nền tảng HSK 1 và có thể dùng ngay Vượt chủ đề (10/10)."
                    : inLevelItems.length ? "Bạn đã làm đúng các câu hợp lệ trong cấp được xếp."
                      : "Chưa có câu khảo sát hợp lệ trong cấp này để nhận xét."}</p>
                )}
                {recommendedLessons.length > 0 && (
                  <>
                    <h3 className="plm-review-heading">Bài ôn cùng nhóm kiến thức</h3>
                    <ul className="plm-insights">
                      {recommendedLessons.map((lesson) => (
                        <li key={lesson.ma_goc_id} className="plm-insight">
                          <b>{SKILL[lesson.ky_nang]} · {lesson.ten_bai}</b>
                          <p className="plm-insight__text">{lesson.ten_cap} · {lesson.ten_chu_de}</p>
                          <div className="plm-chips">
                            <Link className="plm-chip" to={`/hoc-vien/on-luyen/${skillSlug(lesson.ky_nang)}?cap=${lesson.cap_do_id}&bai=${lesson.ma_goc_id}`}>
                              Xem bài ôn
                            </Link>
                            {lesson.bang_chung?.map((number) => (
                              <button key={number} type="button" className="plm-chip" onClick={() => jumpToEvidence(number)}>
                                Xem câu {number}
                              </button>
                            ))}
                          </div>
                        </li>
                      ))}
                    </ul>
                  </>
                )}
                {recommendedLessons.length === 0 && reviewTopics.size > 0 && (
                  <p className="xc-muted">
                    Chưa có bài ôn đang mở cùng nhóm kiến thức. Bạn có thể xem lại lời giải từng câu.
                  </p>
                )}
              </div>
            )}
          </section>
        )}

        {/* KHỐI 3: KẾT QUẢ CHI TIẾT TỪNG CÂU (CÂU 1 – CÂU 10) */}
        <section className="sd-section-card">
          <div className="sd-section-head">
            <div className="sd-section-head__title">
              <Icon name="book" size={18} />
              <h2>
                {isBeginnerTrack
                  ? "Lộ trình khởi đầu đã mở"
                  : `Kết quả chi tiết từng câu (Câu 1 – Câu ${allItems.length})`}
              </h2>
            </div>

            {!isBeginnerTrack && (
              <div className="sd-filter-tabs" role="tablist" aria-label="Lọc kết quả câu khảo sát">
                {[
                  ["all", `Tất cả (${allItems.length})`],
                  ["strong", "Làm đúng"],
                  ["weak", "Chưa đúng & Bỏ qua"],
                ].map(([key, label]) => (
                  <button
                    key={key}
                    type="button"
                    role="tab"
                    aria-selected={filterMode === key}
                    className={`sd-filter-tab${filterMode === key ? " is-active" : ""}`}
                    onClick={() => setFilterMode(key)}
                  >
                    {label}
                  </button>
                ))}
              </div>
            )}
          </div>

          {isBeginnerTrack ? (
            <p className="xc-muted plm-empty">
              Bạn có thể bắt đầu Ôn luyện HSK 1.
            </p>
          ) : filteredItems.length > 0 ? (
            <div className="plm-report-grid">
              {filteredItems.map((c) => {
                const isSkip = c.trang_thai_thao_tac === "bo_qua";
                const isTech = c.trang_thai_thao_tac === "loi_ky_thuat";
                const isRight = c.dung === true;
                const stateCls = isTech ? "" : isRight ? " plm-qcard--right" : isSkip ? " plm-qcard--skip" : " plm-qcard--wrong";
                const badgeCls = isTech ? "" : isRight ? " plm-qbadge--right" : !isSkip ? " plm-qbadge--wrong" : "";
                const stateText = isTech ? "Loại trừ sự cố" : isRight ? "Đúng" : isSkip ? "Đã bỏ qua" : "Sai";
                const noteText = c.nhan_xet || c.giai_thich || "";
                const extraExplain = c.giai_thich && c.giai_thich !== c.nhan_xet ? c.giai_thich : "";

                return (
                  <article
                    key={c.thu_tu}
                    id={`plm-ev-${c.thu_tu}`}
                    className={`plm-qcard${stateCls}${focusSlot === c.thu_tu ? " is-focus" : ""}`}
                  >
                    <div className="plm-qcard__head">
                      <span className="plm-qcard__meta">
                        Câu {c.thu_tu}/{allItems.length} · {c.la_retest ? "Xác nhận nền · " : ""}{c.cap} · {c.ten_ky_nang}
                        {c.nhom_kien_thuc ? ` (${c.nhom_kien_thuc})` : ""}
                      </span>
                      <div className="plm-qcard__badges">
                        <span className={`plm-qbadge${badgeCls}`}>
                          <Icon name={isRight ? "check" : "alert"} size={12} />
                          {stateText}
                        </span>
                      </div>
                    </div>

                    {(c.noi_dung || c.dich_nghia) && (
                      <div className="plm-qcard__stem">
                        {c.cau_hoi_ngan && <p className="plm-qcard__prompt">{c.cau_hoi_ngan}</p>}
                        {c.dang === "sap_xep" && c.dich_nghia && (
                          <p className="plm-qcard__prompt">Sắp xếp câu mang nghĩa: “{c.dich_nghia}”</p>
                        )}
                        {c.noi_dung && (
                          LATIN.test(c.noi_dung) || c.dang === "sap_xep" ? (
                            <span className="hz">{c.noi_dung}</span>
                          ) : (
                            <HanziText text={c.noi_dung} pinyin={c.pinyin} />
                          )
                        )}
                      </div>
                    )}

                    {!isTech && (
                      <div className="plm-qcard__compare">
                        <div className="plm-ans-box">
                          <span className="plm-ans-box__label">Câu trả lời của bạn</span>
                          <span className="plm-ans-box__val">
                            {isSkip ? "Bỏ qua (Chưa biết)" : c.tra_loi || "—"}
                          </span>
                        </div>
                        <div className="plm-ans-box plm-ans-box--std">
                          <span className="plm-ans-box__label">Đáp án </span>
                          <span className="plm-ans-box__val">{c.cau_sua || c.dap_an_dung || "—"}</span>
                        </div>
                      </div>
                    )}

                    {noteText && <p className="plm-qcard__note">{noteText}</p>}
                    {extraExplain && <p className="plm-qcard__note">{extraExplain}</p>}
                    {!isTech && c.cau_hoi_id && (
                      <XiangChat
                        luotId={Number(luotId)}
                        cauHoiId={c.cau_hoi_id}
                        isCorrect={c.dung}
                        sendFn={(t, qId, turns) => askPlacementXiang(t, luotId, qId, turns)}
                      />
                    )}
                  </article>
                );
              })}
            </div>
          ) : (
            <p className="xc-muted plm-empty">
              {filterMode === "weak"
                ? "Bạn không có câu sai hoặc bỏ qua nào trong đề khảo sát này."
                : "Chưa có câu làm đúng trong bộ lọc này."}
            </p>
          )}

          <div className="plm-bottom-cta">
            <span className="xc-muted">Kết quả khảo sát này đã được lưu để bạn xem lại bất cứ lúc nào.</span>
            <Link className="xc-btn" to="/hoc-vien/on-luyen">
              Vào Ôn luyện <Icon name="arrow" size={16} />
            </Link>
          </div>
        </section>
      </div>
    </div>
  );
}
