const EntityCards = ({ entities = {} }) => {
  const keys = Object.keys(entities);

  return (
    <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
      {keys.map((key) => {
        const values = Array.isArray(entities[key]) ? entities[key] : [];
        return (
          <div key={key} className="glass-panel p-4">
            <h3 className="font-display text-lg text-ink-900">{key}</h3>
            <div className="mt-2 flex flex-wrap gap-2">
              {values.length > 0 ? (
                values.map((value, index) => (
                  <span
                    key={`${key}-${index}`}
                    className="rounded-full bg-brand-100 px-3 py-1 text-xs font-medium text-brand-800"
                  >
                    {value}
                  </span>
                ))
              ) : (
                <span className="text-sm text-gray-500">No values detected</span>
              )}
            </div>
          </div>
        );
      })}
    </div>
  );
};

export default EntityCards;
