const escapeRegex = (value) => value.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");

export const highlightTextWithEntities = (text, entities) => {
  if (!text || !entities) {
    return [{ value: text, highlighted: false }];
  }

  const values = Object.values(entities)
    .flatMap((item) => (Array.isArray(item) ? item : []))
    .filter((item) => typeof item === "string" && item.trim().length > 2)
    .slice(0, 100);

  if (values.length === 0) {
    return [{ value: text, highlighted: false }];
  }

  const regex = new RegExp(`(${values.map((token) => escapeRegex(token)).join("|")})`, "gi");
  return text.split(regex).map((chunk) => ({
    value: chunk,
    highlighted: values.some((token) => token.toLowerCase() === chunk.toLowerCase()),
  }));
};
