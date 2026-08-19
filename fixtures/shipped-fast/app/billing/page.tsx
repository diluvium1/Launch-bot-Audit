import { Stripe } from "../../lib/stripe";

const client = new Stripe("sk_test_abc");

export default function Billing() {
  const createdAt = "yesterday";
  return <div>{createdAt}{String(client.key)}</div>;
}
