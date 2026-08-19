export const prisma = {
  item: { findMany: async () => [] as { id: string }[] },
  user: { findMany: async () => [] as { id: string }[] },
  profile: { findFirst: async (_args: { where: { userId: string } }) => null },
};

export function fetchAccessToken() {
  return "tok";
}
