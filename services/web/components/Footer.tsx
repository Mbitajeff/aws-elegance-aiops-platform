import Link from "next/link";

export default function Footer() {
  return (
    <footer className="site-footer">
      <div className="wrap footer-grid">
        <div>
          <div className="logo light">
            ELEGANCE<small>Nairobi</small>
          </div>
          <p>Modern African luxury, tailored in Kenya. A portfolio project: the brand and products are fictional.</p>
        </div>
        <div>
          <h4>Shop</h4>
          <Link href="/shop?collection=evening">Evening</Link>
          <Link href="/shop?collection=tailoring">Tailoring</Link>
          <Link href="/shop?collection=african-prints">African Prints</Link>
          <Link href="/shop?collection=accessories">Accessories</Link>
        </div>
        <div>
          <h4>Help</h4>
          <span>Delivery across Kenya</span>
          <span>Exchanges within 14 days</span>
          <span>Prices in Kenya shillings</span>
        </div>
        <div>
          <h4>Built on AWS</h4>
          <span>Amazon EKS · Terraform · Argo CD</span>
          <span>Operated with Vazi, an AI SRE</span>
          <a href="https://github.com/Mbitajeff/aws-elegance-aiops-platform">Source on GitHub</a>
        </div>
      </div>
    </footer>
  );
}
