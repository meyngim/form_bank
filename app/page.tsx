import Library from "./library";

export default function Home() {
  return <Library readOnly={process.env.VERCEL === "1"} />;
}
