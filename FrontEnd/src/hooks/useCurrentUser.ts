import { useEffect, useState } from "react";

import { getCurrentUser } from "../api/auth";

export interface CurrentUser {
  id: string;
  email: string;
  role: string;
}

export function useCurrentUser(): CurrentUser | null {
  const [user, setUser] = useState<CurrentUser | null>(null);

  useEffect(() => {
    let active = true;

    getCurrentUser()
      .then(({ user: data }) => {
        if (active) {
          setUser({ id: data.user_id, email: data.email, role: data.role });
        }
      })
      .catch(() => undefined);

    return () => {
      active = false;
    };
  }, []);

  return user;
}
