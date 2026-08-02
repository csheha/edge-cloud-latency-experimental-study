// experiments/load_test.js
// k6 load test script — shared by all 6 experiment scripts
// Supports HOST header for Istio hostname-based routing
 
import http from 'k6/http';
import { check, sleep } from 'k6';
import { Rate, Trend } from 'k6/metrics';
 
const errorRate  = new Rate('error_rate');
const respTrend  = new Trend('response_time');
 
export const options = {
  vus: 10,           // 10 concurrent virtual users
  duration: '30s',   // 30 seconds per scenario
  thresholds: {
    http_req_duration: ['p(95)<5000'],  // Allow up to 5s for worst scenarios
    error_rate:        ['rate<0.2'],    // Error rate below 20%
  },
};
 
// Environment variables set by the calling shell script:
//   TARGET_URL  — the URL to hit (NodePort or Ingress)
//   HOST_HEADER — the Host header value for Istio routing (optional)
const BASE_URL    = __ENV.TARGET_URL  || 'http://localhost:5678';
const HOST_HEADER = __ENV.HOST_HEADER || '';
 
export default function () {
  const params = HOST_HEADER
    ? { headers: { 'Host': HOST_HEADER } }
    : {};
 
  const start    = Date.now();
  const response = http.get(BASE_URL, params);
  const duration = Date.now() - start;
 
  respTrend.add(duration);
 
  const success = check(response, {
    'status is 200': r => r.status === 200,
    'has hello':     r => r.body && r.body.includes('hello'),
  });
 
  errorRate.add(!success);
  sleep(0.1);
}
