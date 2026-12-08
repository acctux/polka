return {
  "neovim/nvim-lspconfig",
  opts = {
    inlay_hints = { enabled = false },
    servers = {
      ty = { mason = false },
      yamlls = { mason = false },
      rust_analyzer = { mason = false },
      cssls = { mason = false },
      jsonls = { mason = false },
      lua_ls = { mason = false },
      bashls = { mason = false },
      tombi = { mason = false },
    },
  },
}
