import AxeBuilder from "@axe-core/playwright";
import { expect, type Page } from "@playwright/test";

export const MESSAGE = 'Send ada@example.com the message "The meeting is at three"';

/** Collects what the browser complains about, such as content the security policy blocked. */
export function watchErrors(page: Page): string[] {
  const errors: string[] = [];
  page.on("console", (m) => { if (m.type() === "error" && !m.text().startsWith("Failed to load resource")) errors.push(m.text()); });
  page.on("pageerror", (e) => errors.push(String(e)));
  return errors;
}

export async function login(page: Page, user = `web-${crypto.randomUUID().slice(0, 13)}`): Promise<string> {
  await page.goto("/");
  await page.getByLabel("User name").fill(user);
  await page.getByRole("button", { name: "Log in" }).click();
  await expect(page.getByRole("heading", { name: "How can I help you?" })).toBeVisible();
  return user;
}

export async function ask(page: Page, text: string) {
  await page.getByLabel("Your message").fill(text);
  await page.getByRole("button", { name: "Send", exact: true }).click();
}

export async function accessible(page: Page) {
  await page.waitForTimeout(500); // running transitions have in-between colours
  const { violations } = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21aa", "wcag22aa"]).analyze();
  expect(violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target).join(" | ")}`)).toEqual([]);
}
export async function fits(page: Page) {
  expect(await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)).toBeLessThanOrEqual(0);
}
