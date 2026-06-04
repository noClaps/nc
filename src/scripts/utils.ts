import type { PathLike } from "node:fs";
import { readdir, readFile } from "node:fs/promises";
import { basename, join } from "node:path";

type SidebarItem =
  | {
      label: string;
      collapsed: boolean;
      items: SidebarItem[];
    }
  | { label: string; slug: string };

function capitalise(s: string): string {
  return s[0].toUpperCase() + s.slice(1);
}

async function getTitle(path: PathLike) {
  const file = await readFile(path).then((r) => r.toString());
  const titleLine = file
    .split("\n")
    .find((line) => line.startsWith("title: "))!;
  const [_, title] = titleLine.split(":", 2);
  return title.trim();
}

export async function sidebar(path: PathLike): Promise<SidebarItem[]> {
  const dir = await readdir(path, {
    withFileTypes: true,
  });
  const indexes: SidebarItem[] = dir
    .filter((x) => x.isFile() && x.name == "index.md")
    .map((x) => ({
      label: capitalise(basename(x.parentPath)),
      slug: x.parentPath.replace("src/content/docs/", ""),
    }));
  const dirs: SidebarItem[] = await Promise.all(
    dir
      .filter((x) => x.isDirectory())
      .map(async (x) => ({
        label: capitalise(x.name),
        collapsed: true,
        items: await sidebar(join(x.parentPath, x.name)),
      })),
  );
  const files: SidebarItem[] = await Promise.all(
    dir
      .filter(
        (x) => x.isFile() && x.name.endsWith(".md") && x.name != "index.md",
      )
      .map(async (x) => ({
        label: await getTitle(join(x.parentPath, x.name)),
        slug: join(x.parentPath, x.name.slice(0, -3))
          .replace("src/content/docs/", "")
          .replace("/index", ""),
      })),
  );
  return [...indexes, ...dirs, ...files];
}
