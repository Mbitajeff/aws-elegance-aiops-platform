import AuthForms from "@/components/AuthForms";
import { signOut } from "@/lib/actions";
import { currentUser } from "@/lib/session";

export const dynamic = "force-dynamic";
export const metadata = { title: "Account" };

export default async function Account() {
  const user = await currentUser();
  if (user) {
    return (
      <div className="wrap section narrow">
        <span className="eyebrow">Your account</span>
        <h1>Karibu, {user.name.split(" ")[0]}</h1>
        <p className="muted">Signed in as {user.email}. Your details fill in automatically at checkout.</p>
        <form action={signOut}>
          <button className="btn ghost-dark">Sign out</button>
        </form>
      </div>
    );
  }
  return (
    <div className="wrap section narrow">
      <h1>Account</h1>
      <AuthForms />
    </div>
  );
}
