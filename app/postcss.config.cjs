// The one breakpoint lives in breakpoints.json: CSS reads it as $desktop, TypeScript imports it
const breakpoints = require('./src/styles/breakpoints.json')

module.exports = {
  plugins: {
    'postcss-preset-mantine': {},
    'postcss-simple-vars': {
      variables: {
        'mantine-breakpoint-xs': '36em',
        'mantine-breakpoint-sm': '48em',
        'mantine-breakpoint-md': '62em',
        'mantine-breakpoint-lg': '75em',
        'mantine-breakpoint-xl': '88em',
        // From here up, the desktop layout: 64em is 1024px
        desktop: breakpoints.desktop,
      },
    },
  },
}
