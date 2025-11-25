import React, { useState, useEffect } from "react";
import axios from "axios";

function App() {
  const [feedbacks, setFeedbacks] = useState([]);

  // Fetch feedbacks from backend
  const fetchFeedbacks = async () => {
    try {
      const res = await axios.get("http://127.0.0.1:8000/feedbacks?limit=100");
      setFeedbacks(res.data.results);
    } catch (err) {
      console.error(err);
    }
  };

  useEffect(() => {
    fetchFeedbacks(); // initial fetch

    // Auto-refresh every 30 seconds to get newly processed feedback
    const interval = setInterval(fetchFeedbacks, 30000);
    return () => clearInterval(interval);
  }, []);

  return (
    <div style={{ padding: "20px" }}>
      <h1>Feedback Dashboard (Automatic)</h1>

      <table border="1" cellPadding="5" style={{ marginTop: "20px", width: "100%", borderCollapse: "collapse" }}>
        <thead>
          <tr>
            <th>ID</th>
            <th>Name</th>
            <th>Email</th>
            <th>Feedback</th>
            <th>Category</th>
            <th>Response Sent</th>
            <th>Processed At</th>
          </tr>
        </thead>
        <tbody>
          {feedbacks.map(f => (
            <tr key={f.id}>
              <td>{f.id}</td>
              <td>{f.name}</td>
              <td>{f.email}</td>
              <td>{f.feedback}</td>
              <td>{f.category}</td>
              <td>{f.response_sent ? "Yes" : "No"}</td>
              <td>{f.processed_at ? new Date(f.processed_at).toLocaleString() : ""}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export default App;
