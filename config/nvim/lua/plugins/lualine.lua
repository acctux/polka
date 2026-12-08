-- luacheck: globals vim pcall ipairs table
return {
  "nvim-lualine/lualine.nvim",
  config = function()
    -- Bubbles config for lualine
    -- Author: lokesh-krishna
    -- MIT license, see LICENSE for more details.
    -- stylua: ignore
    local colors = {
      blue = "#0077FF",
      cyan = "#00ff99",
      black = "#1b1c21",
      white = "#F4F5F6",
      red = "#ff3232",
      violet = "#33ccff",
      grey = "#191a1f",
      green = "#828385",
    }

    local bubbles_theme = {
      normal = {
        a = { fg = colors.black, bg = colors.violet },
        b = { fg = colors.white, bg = colors.grey },
        c = { fg = colors.white },
      },
      insert = { a = { fg = colors.black, bg = colors.blue } },
      visual = { a = { fg = colors.black, bg = colors.cyan } },
      replace = { a = { fg = colors.black, bg = colors.red } },
      inactive = {
        a = { fg = colors.white, bg = colors.black },
        b = { fg = colors.white, bg = colors.black },
        c = { fg = colors.white },
      },
    }

    local function format_lint_status()
      local bufnr = vim.api.nvim_get_current_buf()
      local conform = require("conform")
      local lint = require("lint")
      local formatters = {}
      for _, formatter in ipairs(conform.list_formatters(bufnr)) do
        table.insert(formatters, formatter.name)
      end
      local linters = lint.linters_by_ft[vim.bo.filetype] or {}
      local parts = {}
      if #formatters > 0 then
        table.insert(parts, "F:" .. table.concat(formatters, ","))
      end
      if #linters > 0 then
        table.insert(parts, "L:" .. table.concat(linters, ","))
      end
      return table.concat(parts, "  ")
    end

    require("lualine").setup({
      options = {
        theme = bubbles_theme,
        component_separators = "",
        section_separators = { left = "", right = "" },
      },
      sections = {
        lualine_a = {
          { "mode", separator = { left = "" }, right_padding = 2 },
        },
        lualine_b = { "filename", "venv-selector", "diagnostics" },
        lualine_c = {
          "%=",
        },
        lualine_x = {},
        lualine_y = { "lsp_status", format_lint_status, "progress" },
        lualine_z = {
          { "branch", separator = { right = "" }, left_padding = 2 },
        },
      },
      inactive_sections = {
        lualine_a = { "filename" },
        lualine_b = {},
        lualine_c = {},
        lualine_x = {},
        lualine_y = {},
        lualine_z = { "branch" },
      },
      tabline = {},
      extensions = {},
    })
  end,
}
