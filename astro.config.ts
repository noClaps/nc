import { defineConfig } from "astro/config";
import starlight from "@astrojs/starlight";
import { sidebar } from "./src/scripts/utils";
import { pluginTreelight } from "./src/scripts/treelight";

// https://astro.build/config
export default defineConfig({
  site: "https://nc.klado.dev",
  integrations: [
    starlight({
      title: "NC",
      description: "A new language we're working on",
      favicon: "/favicon.svg",
      customCss: ["./src/styles/custom.css"],
      expressiveCode: {
        shiki: false,
        plugins: [pluginTreelight()],
      },
      social: [
        {
          icon: "seti:git",
          label: "Arbor",
          href: "https://arbor.klado.dev/nclang",
        },
        {
          icon: "discord",
          label: "Discord",
          href: "https://discord.gg/RPC6awuu6N",
        },
        {
          icon: "server",
          label: "IRC",
          href: "ircs://glen.klado.dev:6697",
        },
      ],
      sidebar: [
        { label: "NC", slug: "" },
        { label: "Syntax", items: await sidebar("src/content/docs/syntax/") },
      ],
    }),
  ],
});
