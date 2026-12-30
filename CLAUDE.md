1. Type system chặt
Type system là hệ thống kiểu dữ liệu. Khi bạn khai báo một biến là số nguyên, compiler sẽ không cho bạn gán chuỗi "hello" vào đó. "Chặt" ở đây nghĩa là bạn tận dụng type system tới mức tối đa — không dùng any, không dùng kiểu chung chung khi có thể cụ thể hơn.

Ví dụ thực tế: Thay vì viết hàm nhận status: string (chuỗi bất kỳ), bạn khai báo status: "active" | "inactive" | "suspended". Lúc này, nếu ai truyền "actve" (gõ sai), compiler bắt ngay, không cần chờ chạy thử mới phát hiện.

Lợi ích: Bạn chuyển lỗi từ lúc chạy (runtime) sang lúc viết code (compile time). Lỗi lúc viết code rẻ hơn gấp nhiều lần so với lỗi lúc production.



2. Module rõ ranh giới
Module là một khối code có nhiệm vụ riêng. "Rõ ranh giới" nghĩa là mỗi module có một "cửa trước" rõ ràng (public API) và phần còn lại thì đóng kín. Module thanh toán không được lục lọi trực tiếp vào database của module người dùng — nó phải gọi qua API mà module người dùng cung cấp.

Ví dụ thực tế: Hãy tưởng tượng mỗi module là một căn nhà. Bạn giao tiếp qua cửa chính (API). Bạn không được đục tường sang nhà hàng xóm để lấy đồ. Nếu căn nhà bên sửa nội thất bên trong, nhà bạn không bị ảnh hưởng vì bạn chỉ dùng cửa chính.


3. Codemod sửa theo AST
AST (Abstract Syntax Tree) là cây cú pháp trừu tượng — nó là cách máy tính "hiểu" code của bạn, không phải như một dòng văn bản mà như một cây có cấu trúc. Codemod là một script tự động sửa code hàng loạt dựa trên cây cấu trúc này.

Ví dụ thực tế: Bạn muốn đổi tên hàm getUser() thành fetchUser() trong toàn bộ dự án 500 file. Nếu dùng find-and-replace văn bản thông thường, nó có thể sửa nhầm cả biến getUserName hay comment chứa chữ getUser. Codemod hiểu AST, nên nó biết đâu là "lời gọi hàm tên getUser" và chỉ sửa đúng chỗ đó.

Nói đơn giản: Find-and-replace thì nhìn chữ. Codemod thì hiểu nghĩa.

4. Xoá dead code và API cũ
Dead code là code không ai gọi tới nữa — một hàm viết ra nhưng không file nào import, một nhánh if không bao giờ đúng. API cũ là phiên bản cũ của một interface mà bạn đã thay bằng phiên bản mới nhưng chưa dọn.

Tại sao phải xoá? Vì nếu để đó, một AI agent (hoặc dev mới) đọc codebase sẽ thấy cả code cũ lẫn code mới, không biết cái nào đúng, và có thể "học" theo pattern xấu — viết code mới theo kiểu cũ đã bị bỏ.

Ví dụ thực tế: Như dọn nhà — nếu bạn để cả cái bếp cũ hỏng và cái bếp mới trong bếp, khách tới có thể nấu trên bếp hỏng.