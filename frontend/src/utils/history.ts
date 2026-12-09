import type { TFunction } from 'i18next';
import { HistoryItem } from '../types';

/** History жазбасын интерфейс тіліне аударады. Жаңа жазбалар: action = "history.*" коды + JSON details.
 *  Ескі жазбалар (қазақша мәтін) өзгертілмей көрсетіледі — деректер жоғалмайды. */
export function historyText(t: TFunction, h: HistoryItem): { title: string; detail: string } {
  if (!h.action.startsWith('history.')) {
    return { title: h.action, detail: h.details || '' };
  }
  let params: Record<string, unknown> = {};
  try {
    params = h.details ? JSON.parse(h.details) : {};
  } catch {
    params = {};
  }
  return {
    title: String(t(`${h.action}.title`, params as any)),
    detail: String(t(`${h.action}.detail`, { ...params, defaultValue: '' } as any)),
  };
}
