export function ErrorState({ message }: { message: string }) {
  return (
    <div className="border border-red-200 bg-red-50 px-6 py-12 text-center">
      <h2 className="font-serif text-3xl text-red-900">The catalogue could not be loaded</h2>
      <p className="mx-auto mt-3 max-w-lg text-sm leading-7 text-red-800">{message}</p>
    </div>
  );
}
