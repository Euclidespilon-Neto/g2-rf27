import { useEffect, useState } from "react";

import { getMyPermissions } from "../api/permissions";

/** Permissões do usuário logado; `null` enquanto carrega ou se falhar. */
export function usePermissions(): Set<string> | null {
  const [permissions, setPermissions] = useState<Set<string> | null>(null);

  useEffect(() => {
    let active = true;

    getMyPermissions()
      .then((keys) => {
        if (active) setPermissions(new Set(keys));
      })
      .catch(() => undefined);

    return () => {
      active = false;
    };
  }, []);

  return permissions;
}
