import React, { useState } from 'react';
import { motion } from 'framer-motion';
import axios from 'axios';

export function SubscribeCard() {
  const [email, setEmail] = useState('');
  const [message, setMessage] = useState('');
  const [loading, setLoading] = useState(false);
  const [showForm, setShowForm] = useState(false);

  const handleSubscribe = async (e) => {
    e.preventDefault();
    setLoading(true);
    setMessage('');
    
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
      
      setMessage(res.data.message);
      setEmail('');
      setTimeout(() => setShowForm(false), 2000);
    } catch (error) {
      console.error('Subscription error:', error);
      setMessage(error.response?.data?.detail || 'Subscription failed. Try again.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.6 }}
      className="bg-[#161a1d] border border-white/10 rounded-2xl p-8 mt-16 text-center backdrop-blur-sm"
    >
      <div className="text-4xl mb-4 font-bold text-[#00C39A]">T</div>
      <h3 className="text-2xl font-bold text-white mb-3">Stay Updated</h3>
      <p className="text-gray-400 mb-6 leading-relaxed">
        Join 10,000+ readers receiving AI, Tech & Visa insights every week.
      </p>
      {!showForm ? (
        <button
          onClick={() => setShowForm(true)}
          className="bg-[#00e6b8] text-black font-semibold px-8 py-3 rounded-full hover:bg-[#00d4a8] transition-all duration-300 hover:transform hover:-translate-y-1 hover:shadow-[0_10px_30px_rgba(0,230,184,0.3)]"
        >
          Subscribe for Free
        </button>
      ) : (
        <form onSubmit={handleSubscribe} className="w-full max-w-md mx-auto space-y-4">
          <input
            type="email"
            required
            placeholder="Enter your email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            className="w-full p-3 rounded-lg bg-white/10 border border-white/20 text-white placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-[#00e6b8] focus:border-transparent"
          />
          <div className="flex gap-3">
            <button
              type="submit"
              disabled={loading}
              className="flex-1 bg-[#00e6b8] text-black font-semibold py-3 rounded-lg hover:bg-[#00d4a8] transition-all duration-300 disabled:opacity-50"
            >
              {loading ? 'Subscribing...' : 'Subscribe'}
            </button>
            <button
              type="button"
              onClick={() => {
                setShowForm(false);
                setEmail('');
                setMessage('');
              }}
              className="px-4 py-3 text-gray-400 hover:text-white transition-colors"
            >
              Cancel
            </button>
          </div>
        </form>
      )}
      
      {message && (
        <p className={`mt-4 text-sm font-medium ${
          message.includes('successfully') || message.includes('already') ? 'text-green-400' : 'text-red-400'
        }`}>
          {message}
        </p>
      )}
    </motion.div>
  );
}
