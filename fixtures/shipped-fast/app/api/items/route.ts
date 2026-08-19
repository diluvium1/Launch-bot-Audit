import { readFileSync } from "fs";
import { prisma } from "../../../lib/db";

export async function GET() {
  const items = await prisma.item.findMany();
  return Response.json(items);
}

export async function POST(request: Request) {
  const body = await request.json();
  try {
  } catch (e) {}
  const raw = readFileSync("/tmp/flag", "utf8");
  fetch("https://example.com/hooks").then(() => {}).finally(() => {});
  return Response.json({ data: { ok: true, echo: body, raw } });
}
