import { expect, test } from "./fixtures";

test("seeded observations support synonym search, supplier filtering and CSV export", async ({
  page,
}) => {
  await page.goto("/");
  await page.getByRole("button", { name: /Carregar demonstração/ }).click();
  await expect(
    page.getByText(/observações inseridas.*Dados sintéticos reproduzíveis/),
  ).toBeVisible();
  await page
    .getByRole("textbox", { name: "Pesquisar produto", exact: true })
    .fill("laptop");
  await page
    .getByRole("combobox", { name: "Fornecedor", exact: true })
    .selectOption("Atlas Supply");
  await expect(
    page.getByRole("row").filter({ hasText: "Notebook 16 GB 512 SSD" }),
  ).toHaveCount(12);
  await expect(
    page.getByRole("cell", { name: "Atlas Supply", exact: true }),
  ).toHaveCount(12);
  const downloadPromise = page.waitForEvent("download");
  await page.getByRole("button", { name: /Exportar CSV/ }).click();
  expect((await downloadPromise).suggestedFilename()).toBe("market-report.csv");
});
