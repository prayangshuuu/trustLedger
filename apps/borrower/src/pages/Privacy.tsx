import { useAppState } from "../lib/state";
import { TLScaffold } from "../ui";

/** The full privacy notice. Open to everyone, signed in or not. */
export default function Privacy() {
  const s = useAppState();
  const sections: [string, string[]][] = [
    ["notice_test_t", ["notice_test"]],
    ["notice_use_t", ["notice_use", "notice_group"]],
    ["notice_sign_in_t", ["notice_sign_in"]],
    ["notice_where_t", [...(s.hostedAbroad ? ["notice_abroad"] : []), ...(s.externalAi ? ["notice_ai"] : []), "notice_farm"]],
    ["notice_keep_t", ["notice_keep"]],
    ["notice_rights_t", ["notice_rights"]],
    ...(s.privacyContact ? [["notice_contact_t", ["notice_contact"]] as [string, string[]]] : []),
  ];
  return (
    <TLScaffold state={s} title={s.t("notice_title")}>
      {sections.map(([title, lines]) => (
        <section className="source-panel" key={title}>
          <h2 className="section-header">{s.t(title)}</h2>
          {lines.map((line) => <p key={line}>{s.t(line).replace("{contact}", s.privacyContact ?? "")}</p>)}
        </section>
      ))}
    </TLScaffold>
  );
}
