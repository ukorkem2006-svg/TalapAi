export function scoreInterests(activities, answers) {
  const totals = new Map();
  activities.forEach(([key, activity], index) => {
    const rating = answers[index];
    if (!totals.has(key)) totals.set(key, {key, sum: 0, count: 0, rating: 0, example: ''});
    const total = totals.get(key);
    total.sum += rating;
    total.count += 1;
    if (rating > total.rating) {
      total.example = activity;
      total.rating = rating;
    }
  });

  const ordered = [...totals.values()]
    .map(({key, sum, count, rating, example}) => ({key, score: sum / count, rating, example}))
    .sort((left, right) => right.score - left.score);
  const highest = ordered[0].score;
  const balanced = highest === ordered.at(-1).score;
  const leads = balanced || highest <= 3 ? [] : ordered
    .filter(({score}) => score === highest)
    .map(({key}) => key);
  return {ordered, leads, balanced};
}
