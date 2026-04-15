# AI Hedge Fund - Frontend [WIP] 🚧
This project is currently a work in progress.  To track progress, please get updates [here](https://x.com/virattt).

This is the frontend application for the AI Hedge Fund project. It provides a web interface to interact with the AI Hedge Fund system, allowing you to visualize and control the hedge fund operations.

## Overview

This frontend project is built with React and Vite, serving as the client-side component of the AI Hedge Fund system. It connects to the backend API to provide a user-friendly interface for managing the hedge fund trading system and backtester.

This fork also adds a bottom-panel market workspace with an interactive K-line chart powered by `lightweight-charts`.

## Installation

The project contains the minimum dependencies to get up and running, and includes eslint with additional rules to help write clean React code:

```bash
npm install # or `pnpm install` or `yarn install`
```

## Running the Application

Start the application with:

```bash
npm run dev
```

While the application is running, changes made to the code will be automatically reflected in the browser!

## Market Workspace

The frontend now includes:

- A K-line tab in the bottom panel
- Shared selected-symbol state between output views and the market tab
- A-share symbol search and quick range switching
- Realtime quote cards alongside candlestick and volume charts

Ticker links in execution results and backtest output can open the K-line tab directly for the selected symbol.

## Disclaimer

This project is for **educational and research purposes only**.

- Not intended for real trading or investment
- No warranties or guarantees provided
- Creator assumes no liability for financial losses
- Consult a financial advisor for investment decisions

By using this software, you agree to use it solely for learning purposes.
