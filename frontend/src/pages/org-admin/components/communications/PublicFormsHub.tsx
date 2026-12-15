import { useEffect, useState } from "react";
import { fetchOrgAdminEmailTemplates, type OrgAdminEmailTemplate } from "../../../../lib/api";
import { useToast } from "../../../../components/ui/ToastProvider";
import { OrgAdminFormsWorkspace } from "../../OrgAdminForms";

type PublicFormsHubProps = {
  locked?: boolean;
  mode?: "forms" | "surveys";
};

export function PublicFormsHub({ locked = false, mode = "forms" }: PublicFormsHubProps) {
  const { showToast } = useToast();
  const [templates, setTemplates] = useState<OrgAdminEmailTemplate[]>([]);

  useEffect(() => {
    let cancelled = false;
    fetchOrgAdminEmailTemplates({ scope: "all", includeInactive: true })
      .then((response) => {
        if (!cancelled) {
          setTemplates(response.items);
        }
      })
      .catch((err) => {
        if (!cancelled) {
          showToast({
            tone: "error",
            title: "Template non disponibili",
            message: err instanceof Error ? err.message : "Errore caricamento template.",
          });
        }
      });
    return () => {
      cancelled = true;
    };
  }, [showToast]);

  return <OrgAdminFormsWorkspace embedded locked={locked} availableTemplates={templates} mode={mode} />;
}
