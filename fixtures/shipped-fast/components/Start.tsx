export default function Start() {
  const connect = () => fetch("/api/items");
  return (
    <button onClick={() => connect()}>Go</button>
  );
}
