import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

const TimelineChart = ({ timeline = [] }) => {
  const data = timeline.map((item, index) => ({
    ...item,
    idx: index + 1,
  }));

  return (
    <div className="glass-panel p-4">
      <h3 className="font-display text-xl text-ink-900">Event Timeline</h3>
      <div className="mt-4 h-72 w-full">
        <ResponsiveContainer>
          <LineChart data={data}>
            <CartesianGrid strokeDasharray="3 3" stroke="#d1fae5" />
            <XAxis dataKey="date" tick={{ fontSize: 12 }} />
            <YAxis dataKey="idx" tick={{ fontSize: 12 }} />
            <Tooltip />
            <Line type="monotone" dataKey="idx" stroke="#22b568" strokeWidth={3} />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
};

export default TimelineChart;
