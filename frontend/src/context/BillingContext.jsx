import React, { createContext, useContext, useState, useEffect } from 'react';

const BillingContext = createContext();

const HELD_BILLS_KEY = 'aarogyam_held_bills';

export function BillingProvider({ children }) {
  const [cartItems, setCartItems] = useState([]);
  const [customer, setCustomer] = useState(null);
  const [doctor, setDoctor] = useState(null);
  const [paymentMode, setPaymentMode] = useState('CASH');
  const [billDiscountPercent, setBillDiscountPercent] = useState(0);
  const [paidAmount, setPaidAmount] = useState(0);
  const [notes, setNotes] = useState('');
  const [heldBills, setHeldBills] = useState(() => {
    try {
      const saved = localStorage.getItem(HELD_BILLS_KEY);
      return saved ? JSON.parse(saved) : [];
    } catch {
      return [];
    }
  });

  // Save held bills to localStorage
  useEffect(() => {
    localStorage.setItem(HELD_BILLS_KEY, JSON.stringify(heldBills));
  }, [heldBills]);

  // Add Item to Cart (Robust: supports both full batch object or medicine-only with FEFO defaults)
  const addItem = (medicine, batch = null, quantity = 1) => {
    if (!medicine) return;

    let activeBatch = batch;
    if (!activeBatch) {
      if (medicine.batches && medicine.batches.length > 0) {
        activeBatch = medicine.batches[0];
      } else if (medicine.batchNumber) {
        activeBatch = {
          batchNumber: medicine.batchNumber,
          id: medicine.batchId || `bat-${Date.now()}`,
          expiryDate: medicine.expiryDate || '2027-12-31',
          quantity: medicine.availableStock || medicine.totalStock || 100,
          mrp: medicine.mrp || medicine.sellingPrice || 50,
          sellingPrice: medicine.sellingPrice || medicine.mrp || 45
        };
      } else {
        const medId = medicine.medicineId || medicine.id || '0001';
        activeBatch = {
          batchNumber: `BAT-${String(medId).slice(-4)}`,
          id: `bat-${Date.now()}`,
          expiryDate: '2027-12-31',
          quantity: medicine.totalStock || 100,
          mrp: medicine.mrp || medicine.sellingPrice || 50,
          sellingPrice: medicine.sellingPrice || medicine.mrp || 45
        };
      }
    }

    setCartItems((prev) => {
      const medId = medicine.medicineId || medicine.id;
      const existingIdx = prev.findIndex(
        (item) => item.medicineId === medId && item.batchNumber === activeBatch.batchNumber
      );

      if (existingIdx >= 0) {
        const updated = [...prev];
        const newQty = updated[existingIdx].quantity + quantity;
        const maxAvail = activeBatch.quantity || updated[existingIdx].availableStock || 9999;
        updated[existingIdx].quantity = Math.min(newQty, maxAvail);
        return updated;
      }

      const unitPrice = Number(activeBatch.sellingPrice || activeBatch.mrp || medicine.sellingPrice || medicine.mrp || 0);
      const mrp = Number(activeBatch.mrp || medicine.mrp || unitPrice);
      const gstRate = Number(medicine.gstRate || 12.0);

      const newItem = {
        medicineId: medId,
        id: medId,
        medicineName: medicine.name || medicine.medicineName,
        genericName: medicine.genericName || '',
        storageLocation: medicine.storageLocation || 'A1',
        manufacturer: medicine.manufacturer || '',
        hsnCode: medicine.hsnCode || '3004',
        batchNumber: activeBatch.batchNumber || 'BAT-001',
        batchId: activeBatch.id || `bat-${Date.now()}`,
        expiryDate: activeBatch.expiryDate || '2027-12-31',
        availableStock: Number(activeBatch.quantity || medicine.totalStock || 100),
        quantity: Math.max(1, Math.min(quantity, Number(activeBatch.quantity || 9999))),
        unitPrice,
        mrp,
        discountPercent: 0,
        gstRate,
        packSize: medicine.packSize || '10s',
        unit: medicine.unit || 'Strip',
        volumeMl: medicine.volumeMl || 0,
        scheduleCategory: medicine.scheduleCategory || 'OTC'
      };
      return [...prev, newItem];
    });
  };

  // Robust update quantity supporting either index (0, 1..) or medicineId ('MED-123')
  const updateQuantity = (identifier, qty) => {
    setCartItems((prev) => {
      const updated = [...prev];
      let idx = typeof identifier === 'number'
        ? identifier
        : updated.findIndex((i) => i.medicineId === identifier || i.id === identifier);

      if (idx >= 0 && idx < updated.length) {
        const item = updated[idx];
        const safeQty = Math.max(1, Math.min(qty, item.availableStock || 9999));
        updated[idx] = { ...item, quantity: safeQty };
      }
      return updated;
    });
  };

  // Robust update discount supporting either index or medicineId
  const updateItemDiscount = (identifier, discountPercent) => {
    setCartItems((prev) => {
      const updated = [...prev];
      let idx = typeof identifier === 'number'
        ? identifier
        : updated.findIndex((i) => i.medicineId === identifier || i.id === identifier);

      if (idx >= 0 && idx < updated.length) {
        updated[idx] = {
          ...updated[idx],
          discountPercent: Math.max(0, Math.min(100, Number(discountPercent) || 0))
        };
      }
      return updated;
    });
  };

  // Update Batch on specific row
  const updateBatch = (identifier, newBatch) => {
    if (!newBatch) return;
    setCartItems((prev) => {
      const updated = [...prev];
      let idx = typeof identifier === 'number'
        ? identifier
        : updated.findIndex((i) => i.medicineId === identifier || i.id === identifier);

      if (idx >= 0 && idx < updated.length) {
        const item = updated[idx];
        const newUnitPrice = Number(newBatch.sellingPrice || newBatch.mrp || item.unitPrice);
        const newMrp = Number(newBatch.mrp || item.mrp);
        updated[idx] = {
          ...item,
          batchNumber: newBatch.batchNumber,
          batchId: newBatch.id || item.batchId,
          expiryDate: newBatch.expiryDate || item.expiryDate,
          availableStock: Number(newBatch.quantity || item.availableStock),
          unitPrice: newUnitPrice,
          mrp: newMrp
        };
      }
      return updated;
    });
  };

  // Robust remove item supporting either index or medicineId
  const removeItem = (identifier) => {
    setCartItems((prev) => {
      if (typeof identifier === 'number') {
        return prev.filter((_, i) => i !== identifier);
      }
      return prev.filter((i) => i.medicineId !== identifier && i.id !== identifier);
    });
  };

  const clearCart = () => {
    setCartItems([]);
    setCustomer(null);
    setDoctor(null);
    setBillDiscountPercent(0);
    setPaidAmount(0);
    setNotes('');
    setPaymentMode('CASH');
  };

  // Hold current cart
  const holdBill = () => {
    if (cartItems.length === 0) return false;
    const newHold = {
      id: 'HOLD_' + Date.now(),
      timestamp: new Date().toISOString(),
      customer,
      doctor,
      cartItems,
      billDiscountPercent,
      paymentMode,
      notes,
      totalAmount: grandTotal
    };
    setHeldBills((prev) => [newHold, ...prev]);
    clearCart();
    return true;
  };

  // Recall held cart
  const recallBill = (holdId) => {
    const target = heldBills.find((h) => h.id === holdId);
    if (!target) return false;
    setCartItems(target.cartItems || []);
    setCustomer(target.customer || null);
    setDoctor(target.doctor || null);
    setBillDiscountPercent(target.billDiscountPercent || 0);
    setPaymentMode(target.paymentMode || 'CASH');
    setNotes(target.notes || '');
    setHeldBills((prev) => prev.filter((h) => h.id !== holdId));
    return true;
  };

  const deleteHeldBill = (holdId) => {
    setHeldBills((prev) => prev.filter((h) => h.id !== holdId));
  };

  // Totals calculations
  let rawSubtotal = 0;
  let itemDiscountTotal = 0;
  let taxableTotal = 0;
  let cgstTotal = 0;
  let sgstTotal = 0;

  cartItems.forEach((item) => {
    const lineTotal = item.unitPrice * item.quantity;
    const discAmt = (lineTotal * (item.discountPercent || 0)) / 100;
    const netLine = Math.max(0, lineTotal - discAmt);
    const gst = item.gstRate || 12;
    const taxable = netLine / (1 + gst / 100);
    const tax = netLine - taxable;

    rawSubtotal += lineTotal;
    itemDiscountTotal += discAmt;
    taxableTotal += taxable;
    cgstTotal += tax / 2;
    sgstTotal += tax / 2;
  });

  const netItemsTotal = rawSubtotal - itemDiscountTotal;
  const billDiscountAmount = (netItemsTotal * (billDiscountPercent || 0)) / 100;
  const afterBillDiscount = Math.max(0, netItemsTotal - billDiscountAmount);
  const grandTotal = Math.round(afterBillDiscount);
  const roundOff = Number((grandTotal - afterBillDiscount).toFixed(2));
  const totalTax = Number((cgstTotal + sgstTotal).toFixed(2));
  const totalDiscount = Number((itemDiscountTotal + billDiscountAmount).toFixed(2));

  return (
    <BillingContext.Provider
      value={{
        cartItems,
        customer,
        doctor,
        paymentMode,
        billDiscountPercent,
        paidAmount,
        notes,
        heldBills,
        addItem,
        updateQuantity,
        updateItemDiscount,
        updateBatch,
        removeItem,
        clearCart,
        holdBill,
        recallBill,
        deleteHeldBill,
        setCustomer,
        setDoctor,
        setPaymentMode,
        setBillDiscountPercent,
        setPaidAmount,
        setNotes,
        subtotal: Number(rawSubtotal.toFixed(2)),
        itemDiscountTotal: Number(itemDiscountTotal.toFixed(2)),
        billDiscountAmount: Number(billDiscountAmount.toFixed(2)),
        totalDiscount,
        taxableAmount: Number(taxableTotal.toFixed(2)),
        cgstAmount: Number(cgstTotal.toFixed(2)),
        sgstAmount: Number(sgstTotal.toFixed(2)),
        totalTax,
        roundOff,
        grandTotal
      }}
    >
      {children}
    </BillingContext.Provider>
  );
}

export function useBilling() {
  const context = useContext(BillingContext);
  if (!context) {
    throw new Error('useBilling must be used within a BillingProvider');
  }
  return context;
}
