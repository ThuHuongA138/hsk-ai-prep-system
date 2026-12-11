import { useEffect, useState } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router-dom";

import { useRequest } from "../../../shared/api/useRequest.js";
import Icon from "../../../shared/components/Icon.jsx";
import { useAuth } from "../../auth/context/AuthContext.jsx";
import DailyMissions from "../../notebook/components/DailyMissions.jsx";
import "../../../shared/styles/catalog.css";
import { getSkillPath, startLesson, startSkip } from "../api/practiceApi.js";
import PathMap from "../components/PathMap.jsx";
import { findSkill, skillApi } from "../utils/skills.js";
import "../styles/practice.css";
import "../styles/mapLayout.css";

export default function PracticeMapPage() {
  const { kyNang } = useParams();
  const [params, setParams] = useSearchParams();
  const skill = findSkill(kyNang);
  const capParam = Number(params.get("cap")) || null;
  const { token } = useAuth();
  const navigate = useNavigate();
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState("");
  useEffect(() => {
    setNotice("");
  }, [kyNang, capParam]);
  const { data, error, loading } = useRequest(
    skill ? (signal) => getSkillPath(token, skillApi(skill.slug), capParam, signal) : null,
    [token, kyNang, capParam]
  );

  async function begin(slot) {
    if (slot.luot_dang_lam) { navigate(`/on-luyen/bai/${slot.luot_dang_lam}`); return; }
    setBusy(true);
    setNotice("");
    try {
      const res = await startLesson(token, slot.ma_goc_id);
      navigate(`/on-luyen/bai/${res.luot_id}`);
    } catch (err) {
      setNotice(err?.message || "Không mở được bài");
      setBusy(false);
    }
  }

  async function skip(land) {
    setBusy(true);
    setNotice("");
    try {
      const res = await startSkip(token, land.ma_goc_id);
      navigate(`/on-luyen/vuot/${res.luot_id}`);
    } catch (err) {
      setNotice(err?.message || "Không mở được kiểm tra vượt");
      setBusy(false);
    }
  }

  if (!skill) return <section className="xc"><p role="alert">Kỹ năng không hợp lệ.</p></section>;
  const next = data?.bai_tiep;
  const requested = Number(params.get("bai"));
  const selected = requested && data?.chu_de?.some((topic) =>
    topic.o.some((slot) => slot.ma_goc_id === requested && slot.trang_thai !== "khoa"));
  const current = selected ? requested : next?.ma_goc_id;

  return (
    <section className="xc sp-page">
      <div className="sp-top2">
        <Link className="sp-back" to="/hoc-vien/on-luyen" aria-label="Chọn kỹ năng khác"><Icon name="arrowLeft" /></Link>
        <h1>{skill.label}{data?.cap_do && <small> · {data.cap_do.ten}</small>}</h1>
      </div>
      {loading && <p className="xc-muted">Đang tải...</p>}
      {error && <p role="alert">{error}</p>}
      {data && (
        <>
          <div className="sp-tabs" role="tablist" aria-label="Cấp HSK">
            {data.cap.map((c) => (
              <button key={c.id} type="button" role="tab" aria-selected={data.cap_do?.id === c.id}
                className={`sp-tab${c.mo ? "" : " is-locked"}`} onClick={() => setParams({ cap: String(c.id) })}>
                <b>{c.ten}</b>
                <small>{!c.mo ? "Chưa mở" : c.so_bai ? `${c.da_xong}/${c.so_bai} bài` : "Chưa có bài"}</small>
              </button>
            ))}
          </div>
          {notice && (
            <div className="sp-notice">
              <p role="alert">{notice}</p>
              {/năng lượng/i.test(notice) && <DailyMissions compact onClaimed={() => setNotice("")} />}
            </div>
          )}
          {!data.cap_do?.mo ? (
            <>
              {data.cap_do && (
                <div className="xc-empty"><p>{data.cap_do.ten} đang khóa. Hoàn thành điều kiện lên cấp trước khi vào Ôn luyện.</p></div>
              )}
              {data.chu_de.length > 0 && (
                <PathMap lands={data.chu_de} currentId={null} onStart={begin} busy={busy} freeEnergy={data.cap_do?.thu_tu === 1}
                  lockText={`${data.cap_do.ten} chưa mở. Hoàn thành Ôn luyện và đạt Thi thử để lên cấp.`} />
              )}
            </>
          ) : data.chu_de.length === 0 ? (
            <div className="xc-empty"><p>{skill.label} chưa có chủ đề nào được xuất bản ở cấp này.</p></div>
          ) : (
            <PathMap lands={data.chu_de} currentId={current} onStart={begin} onSkip={skip} skipLocked={Boolean(data?.vuot_bi_khoa)} busy={busy} freeEnergy={data.cap_do?.thu_tu === 1} />
          )}
        </>
      )}
    </section>
  );
}
