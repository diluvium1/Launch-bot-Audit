import { fetchAccessToken } from "../lib/db";

export default async function Page() {
  const accessToken = fetchAccessToken();
  return <main>{accessToken}</main>;
}
