export default function Stars({ rating, reviews }: { rating: number; reviews: number }) {
  const full = Math.round(rating);
  return (
    <span className="stars" aria-label={`Rated ${rating} out of 5 from ${reviews} reviews`}>
      <span aria-hidden>{"★".repeat(full)}{"☆".repeat(5 - full)}</span>
      <small>
        {rating.toFixed(1)} ({reviews})
      </small>
    </span>
  );
}
