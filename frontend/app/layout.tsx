import "./style.css";
export const metadata = {
  title: "FieldSathi AI • Synergyy",
  manifest: "/manifest.webmanifest",
};
export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
