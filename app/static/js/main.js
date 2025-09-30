const formatter = new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency: 'USD',
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
});

let priceHistory = {
    BTC: [],
    ETH: [],
    CUSD: [],
    labels: []
};
let priceChart;

//Fetch Price Data
async function fetchLatestPrice(symbol) {
    try {
        const response = await fetch(`/prices/${symbol}/latest`); 
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        const data = await response.json();
        return data;
    } catch (error) {
        console.error(`Error fetching ${symbol} price:`, error);
        document.getElementById(`card-${symbol}`).querySelector('.price-value').textContent = "API Error";
        return null;
    }
}

async function updateAllPrices() {
    const symbols = ['BTC', 'ETH', 'CUSD']; 
    const prices = await Promise.all(symbols.map(fetchLatestPrice));
    const now = new Date().toLocaleTimeString();

    let chartUpdateRequired = false;
    symbols.forEach((symbol, index) => {
        const data = prices[index];
        const card = document.getElementById(`card-${symbol}`);
        
        if (data && data.price_usd) {
            const price = data.price_usd;
            card.querySelector('.price-value').textContent = formatter.format(price);
            if (priceHistory[symbol].length === 0 || priceHistory[symbol][priceHistory[symbol].length - 1] !== price) {
                priceHistory[symbol].push(price);
                chartUpdateRequired = true;
            }
        }
    });
    if (chartUpdateRequired) {
        priceHistory.labels.push(now);
        if (priceHistory.labels.length > 10) {
            priceHistory.labels.shift();
            symbols.forEach(s => priceHistory[s].shift());
        }
        updatePriceChart();
    }
}

//Charting with Chart.js
function initPriceChart() {
    const ctx = document.getElementById('priceChart').getContext('2d');
    priceChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: priceHistory.labels,
            datasets: [
                {
                    label: 'BTC Price (USD)',
                    data: priceHistory.BTC,
                    borderColor: 'rgb(247, 147, 26)',
                    tension: 0.1
                },
                {
                    label: 'ETH Price (USD)',
                    data: priceHistory.ETH,
                    borderColor: 'rgb(108, 122, 137)',
                    tension: 0.1
                },
                 {
                    label: 'CUSD Price (USD)', 
                    data: priceHistory.CUSD,
                    borderColor: 'rgb(69, 178, 97)',
                    tension: 0.1
                }
            ]
        },
        options: {
            responsive: true,
            scales: {
                y: {
                    beginAtZero: false,
                    title: {
                        display: true,
                        text: 'Price (USD)'
                    }
                }
            }
        }
    });
}

function updatePriceChart() {
    if (priceChart) {
        priceChart.data.labels = priceHistory.labels;
        priceChart.data.datasets[0].data = priceHistory.BTC;
        priceChart.data.datasets[1].data = priceHistory.ETH;
        priceChart.data.datasets[2].data = priceHistory.CUSD; 
        priceChart.update();
    }
}


//Fetch TVL Data
async function fetchTVL(protocolName) {
    const resultDiv = document.getElementById('tvl-result');
    const valueP = document.getElementById('tvl-value');
    const protocolP = document.getElementById('tvl-protocol');
    const descP = document.getElementById('tvl-desc');
    
    valueP.textContent = "TVL: Fetching...";
    protocolP.textContent = `Protocol: ${protocolName}`;
    descP.textContent = "Description: ...";

    try {
        const response = await fetch(`/tvl/${protocolName}`);
        const data = await response.json();

        if (!response.ok) {
             throw new Error(data.detail || `Error: Status ${response.status}`);
        }
        
        const tvlValue = parseFloat(data.tvl_usd);
        
        protocolP.textContent = `Protocol: ${data.protocol}`;
        valueP.textContent = `TVL: ${formatter.format(tvlValue)}`;
        descP.textContent = `Description: ${data.description}`;
        
    } catch (error) {
        console.error(`Error fetching TVL for ${protocolName}:`, error);
        valueP.textContent = "TVL: Error fetching data or protocol not found.";
        descP.textContent = `Error detail: ${error.message}`;
    }
}
document.addEventListener('DOMContentLoaded', () => {
    initPriceChart();
    updateAllPrices();
    setInterval(updateAllPrices, 30000); 
    document.getElementById('tvl-form').addEventListener('submit', (e) => {
        e.preventDefault();
        const protocolName = document.getElementById('protocol-input').value.trim();
        if (protocolName) {
            fetchTVL(protocolName);
        }
    });
    
    fetchTVL(document.getElementById('protocol-input').value);
});