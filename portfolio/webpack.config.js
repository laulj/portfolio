var path = require("path");
var BundleTracker = require('webpack-bundle-tracker');

module.exports = {
    mode: 'production',
    context: __dirname,

    entry: {
        index: './assets/js/index',
        layout: './assets/js/layout',
        dashboard: './assets/js/dashboard',
        transaction: './assets/js/transaction',
        transactionHistory: './assets/js/transactionHistory',
    },

    // Django serves the files, so the bundle map only needs their names
    output: {
        path: path.resolve('./assets/dist/'),
        filename: "[name]-[fullhash].js",
    },

    plugins: [
        new BundleTracker({ filename: './webpack-stats.json' }),
    ],

    module: {
        rules: [
            { test: /\.jsx?$/, exclude: /node_modules/, use: 'babel-loader' }, // to transform JSX into JS
        ],
    },

    resolve: {
        modules: ['node_modules', 'bower_components'],
        extensions: ['', '.js', '.jsx']
    },
}
