import { useState, useEffect } from 'react';
import { BulbOutlined } from '@ant-design/icons';
import '../../styles/index.css';

const QUOTES = [
  "相信自己，你的潜力无限。",
  "每一个不曾起舞的日子，都是对生命的辜负。",
  "机会总是留给有准备的人。",
  "坚持就是胜利，未来属于你。",
  "你的每一次努力，都在为未来铺路。",
  "不要等待机会，而要创造机会。",
  "梦想不是梦，是行动的开始。",
  "星光不问赶路人，时光不负有心人。",
  "每一次跌倒，都是为了更高地飞翔。",
  "不论路途多么遥远，只要开始，就已经在路上了。"
];

export default function Encouragement() {
  const [quote, setQuote] = useState('');
  const [visible, setVisible] = useState(false);

  useEffect(() => {
    // Random quote on mount
    const randomQuote = QUOTES[Math.floor(Math.random() * QUOTES.length)];
    setQuote(randomQuote);
    setVisible(true);

    // Optional: Rotate quotes periodically
    const interval = setInterval(() => {
        setVisible(false);
        setTimeout(() => {
            const nextQuote = QUOTES[Math.floor(Math.random() * QUOTES.length)];
            setQuote(nextQuote);
            setVisible(true);
        }, 500); // Wait for fade out
    }, 10000); // Change every 10 seconds

    return () => clearInterval(interval);
  }, []);

  return (
    <div 
      className={`glass-card animate-fade-in-up`}
      style={{
        padding: '1rem',
        marginTop: 'auto',
        marginBottom: '1rem',
        borderRadius: 'var(--radius-md)',
        background: 'rgba(255, 255, 255, 0.1)',
        border: '1px solid rgba(255, 255, 255, 0.1)',
        color: 'var(--color-silver)',
        textAlign: 'center',
        opacity: visible ? 1 : 0,
        transition: 'opacity 0.5s ease-in-out',
        width: '90%',
        marginLeft: '5%',
        marginRight: '5%'
      }}
    >
      <div style={{ fontSize: '1.2rem', marginBottom: '0.5rem', color: 'var(--color-accent)' }}>
        <BulbOutlined />
      </div>
      <p style={{ 
        fontSize: '0.9rem', 
        fontFamily: 'var(--font-display)', 
        lineHeight: '1.4',
        margin: 0,
        fontStyle: 'italic'
      }}>
        "{quote}"
      </p>
    </div>
  );
}
