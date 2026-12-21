import { api } from "../api";

export interface Profile {
  name: string;
  city: string;
}

export async function loadProfile(id: string): Promise<Profile> {
  const user = await api.getUser(id);
  console.log("user", user);
  const city = (user as any).address.city;
  return { name: user.name, city };
}
