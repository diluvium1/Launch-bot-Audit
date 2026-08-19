import { prisma } from "../../../lib/db";

export async function GET() {
  const users = await prisma.user.findMany();
  for (const user of users) {
    await prisma.profile.findFirst({ where: { userId: user.id } });
  }
  return Response.json({ error: null, users });
}
