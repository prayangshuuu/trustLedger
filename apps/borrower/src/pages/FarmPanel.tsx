import { FormEvent, useState } from "react";
import { Json } from "../lib/api";
import { num2 } from "../lib/l10n";
import { useAppState } from "../lib/state";
import { Icon, Spinner, useShowError } from "../ui";

const crops = ["boro", "aman"] as const;

/** Rice farmers: checks the field on satellite images and shows a 12-month cash-flow forecast. */
export default function FarmPanel() {
  const s = useAppState();
  const showError = useShowError(s);
  const [picked, setPicked] = useState<string[]>(["aman"]);
  const [area, setArea] = useState("");
  const [lat, setLat] = useState("");
  const [lon, setLon] = useState("");
  const [busy, setBusy] = useState(false);
  const [locating, setLocating] = useState(false);
  const [noLocation, setNoLocation] = useState(false);
  const farm = s.farm;

  const inBangladesh = Number(lat) >= 20.5 && Number(lat) <= 26.7 && Number(lon) >= 88 && Number(lon) <= 92.7;
  const valid = Number(area) > 0 && Number(area) <= 2000 && inBangladesh && picked.length > 0;

  const locate = () => {
    setLocating(true);
    setNoLocation(false);
    navigator.geolocation.getCurrentPosition(
      (p) => {
        setLat(p.coords.latitude.toFixed(3));
        setLon(p.coords.longitude.toFixed(3));
        setLocating(false);
      },
      () => {
        setNoLocation(true);
        setLocating(false);
      },
      { enableHighAccuracy: true, timeout: 20000 },
    );
  };

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setBusy(true);
    try {
      s.farm = await s.api.assessFarm(s.userId!, Number(lat), Number(lon), Number(area), picked);
      s.notify();
    } catch (e) {
      showError(e);
    } finally {
      setBusy(false);
    }
  };

  const monthName = (month: string) =>
    new Date(`${month}-01T00:00:00`).toLocaleDateString(s.lang === "bn" ? "bn-BD" : "en-GB", { month: "short", year: "numeric" });
  const active = ((farm?.months ?? []) as Json[]).filter((m) => m.income_bdt > 0 || m.cost_bdt > 0);

  return (
    <section className="source-panel" data-testid="farm_panel">
      <div className="panel-heading">
        <span className="source-icon"><Icon name="chart" size={21} /></span>
        <h2>{s.t("src_farm")}</h2>
      </div>
      <p className="muted">{s.t("farm_intro")}</p>
      <form onSubmit={submit}>
        <fieldset className="farm-crops">
          <legend>{s.t("farm_crops")}</legend>
          {crops.map((crop) => (
            <label key={crop}>
              <input
                type="checkbox"
                checked={picked.includes(crop)}
                onChange={(e) => setPicked(e.target.checked ? [...picked, crop] : picked.filter((c) => c !== crop))}
              />
              {s.t(`crop_${crop}`)}
            </label>
          ))}
        </fieldset>
        <label className="field">
          <span>{s.t("farm_area")}</span>
          <input className="input" data-testid="farm_area" inputMode="decimal" value={area} onChange={(e) => setArea(e.target.value)} />
        </label>
        <div className="farm-location">
          <label className="field">
            <span>{s.t("latitude")}</span>
            <input className="input" data-testid="farm_lat" inputMode="decimal" value={lat} onChange={(e) => setLat(e.target.value)} />
          </label>
          <label className="field">
            <span>{s.t("longitude")}</span>
            <input className="input" data-testid="farm_lon" inputMode="decimal" value={lon} onChange={(e) => setLon(e.target.value)} />
          </label>
        </div>
        {lat !== "" && lon !== "" && !inBangladesh && <p className="notice notice-warn" role="alert">{s.t("farm_outside")}</p>}
        {noLocation && <p className="notice notice-warn" role="alert">{s.t("farm_no_location")}</p>}
        <div className="wrap">
          <button className="btn btn-outlined" type="button" disabled={locating || busy} onClick={locate}>
            {locating ? <Spinner size={18} /> : s.t("farm_here")}
          </button>
          <button className="btn btn-outlined" data-testid="farm_check" disabled={!valid || busy}>{s.t("farm_check")}</button>
        </div>
      </form>
      {busy && <p className="inline-status" role="status"><Spinner size={18} />{s.t("farm_checking")}</p>}
      {!busy && farm && (
        <div data-testid="farm_result" role="status">
          {(farm.seasons as Json[]).map((c) => (
            <p className={`inline-status ${c.status === "seen" ? "success-text" : ""}`} key={c.crop}>
              <Icon name={c.status === "seen" ? "check_circle" : "warning"} size={18} />
              {`${s.t(`crop_${c.crop}`)}: ${s.t(`farm_${c.status}`)}`}
            </p>
          ))}
          {active.length > 0 && (
            <>
              <table className="farm-table">
                <thead><tr><th>{s.t("month")}</th><th>{s.t("farm_income")}</th><th>{s.t("farm_cost")}</th></tr></thead>
                <tbody>
                  {active.map((m) => (
                    <tr key={m.month}>
                      <td>{monthName(m.month)}</td>
                      <td>{m.income_bdt ? `৳${num2(m.income_bdt, s.lang)}` : "–"}</td>
                      <td>{m.cost_bdt ? `৳${num2(m.cost_bdt, s.lang)}` : "–"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
              <p className="muted">{s.t("farm_estimate")}</p>
              {farm.repay_after && <p>{`${s.t("farm_repay")} ${monthName(farm.repay_after)}`}</p>}
            </>
          )}
        </div>
      )}
    </section>
  );
}
