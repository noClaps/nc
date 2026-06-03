// @ts-check
import { defineConfig } from "astro/config";
import starlight from "@astrojs/starlight";

// https://astro.build/config
export default defineConfig({
  site: "https://nc.klado.dev",
  integrations: [
    starlight({
      title: "NC",
      description: "A new language we're working on",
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
      ],
    }),
  ],
});
