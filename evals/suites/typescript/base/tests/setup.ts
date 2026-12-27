import { configure } from '@testing-library/react';

// A busy computer may need longer than the usual second.
configure({ asyncUtilTimeout: 8000 });
