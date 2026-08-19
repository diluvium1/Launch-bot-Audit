export class Stripe {
  constructor(public key: string) {}
}
export const stripe = new Stripe("sk_test_abc");
