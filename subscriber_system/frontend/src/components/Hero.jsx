import React, { useState } from 'react';
import axios from 'axios';

export default function Hero() {
  const [email, setEmail] = useState('');
  const [msg, setMsg] = useState('');
  const [loading, setLoading] = useState(false);

  const handleSubscribe = async (e) => {
    e.preventDefault();
    setLoading(true);
    setMsg('');
    
    try {
      const res = await axios.post(
        `${import.meta.env.VITE_API_URL}/subscribe`,
        new URLSearchParams({ email }),
        {
          headers: {
            'Content-Type': 'application/x-www-form-urlencoded'
          }
        }
      );
      
      setMsg(res.data.message);
      setEmail('');
    } catch (error) {
      console.error('Subscription error:', error);
      
      if (error.response?.data?.detail) {
        setMsg(error.response.data.detail);
      } else {
        setMsg('Subscription failed. Try again.');
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <section className="flex-1 flex flex-col items-center justify-center px-6 py-20">
      {/* Rocket Icon */}
      <div className="text-8xl mb-8 animate-fadeIn font-bold text-[#00C39A]">T</div>

      {/* Heading */}
      <h1 className="text-5xl sm:text-6xl lg:text-7xl font-bold text-[#5afad6] mb-6 text-center animate-fadeIn">
        AI + Visa Digest
      </h1>

      {/* Tagline */}
      <p className="text-lg sm:text-xl text-[#d1d1d1] max-w-3xl mb-12 text-center leading-relaxed animate-fadeIn">
        Get AI, Tech, and Visa updates in 5 minutes. Join thousands who receive concise daily news and insights.
      </p>

      {/* Subscription Form */}
      <form
        onSubmit={handleSubscribe}
        className="flex flex-col sm:flex-row bg-white rounded-xl overflow-hidden w-full max-w-lg shadow-2xl animate-fadeIn"
      >
        <input
          type="email"
          required
          placeholder="Enter your email"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          className="flex-1 p-4 text-black outline-none placeholder-gray-500 text-lg"
        />
        <button
          type="submit"
          disabled={loading}
          className="bg-[#5afad6] text-black font-semibold px-8 py-4 hover:bg-[#4be8c0] hover:shadow-[0_0_15px_#5afad6] transition-all duration-300 disabled:opacity-50 disabled:cursor-not-allowed whitespace-nowrap"
        >
          {loading ? 'Subscribing...' : 'Subscribe for Free'}
        </button>
      </form>

      {/* Message */}
      {msg && (
        <p className={`mt-6 text-sm font-medium animate-fadeIn ${
          msg.includes('successfully') ? 'text-green-400' : 'text-red-400'
        }`}>
          {msg}
        </p>
      )}
    </section>
  );
}
